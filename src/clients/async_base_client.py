import asyncio

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import httpx

from src.config import Settings

from src.resilience.rate_limiter import (
    TokenBucketRateLimiter
)

from src.resilience.circuit_breaker import (
    CircuitBreaker
)

from src.resilience.retry_policy import (
    RetryPolicy,
    parse_retry_after
)

from src.exceptions import (
    APIAuthenticationError,
    APIResponseError,
    RetryableAPIError,
    RetryableRateLimitError
)


class AsyncBaseAPIClient(ABC):

    def __init__(self, settings: Settings):

        self.settings = settings

        self.client = httpx.AsyncClient(
            base_url=settings.api_base_url,
            timeout=httpx.Timeout(
                settings.api_timeout,
                connect=5.0
            ),
            limits=httpx.Limits(
                max_connections=10,
                max_keepalive_connections=5
            )
        )

        self.semaphore = asyncio.Semaphore(
            settings.max_concurrent_requests
        )

        self.rate_limiter = TokenBucketRateLimiter(
            rate=settings.api_requests_per_minute / 60,
            capacity=settings.api_bucket_capacity
        )

        self.circuit_breaker = CircuitBreaker(
            failure_threshold=(
                settings.circuit_failure_threshold
            ),
            recovery_timeout=(
                settings.circuit_recovery_timeout
            )
        )

        self.retry_policy = RetryPolicy(
            max_retries=settings.api_max_retries
        )

    @abstractmethod
    def get_auth_params(self) -> Dict[str, Any]:
        raise NotImplementedError

    async def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        request_params = {
            **(params or {}),
            **self.get_auth_params()
        }

        retryer = self.retry_policy.create()

        return await retryer(
            self._request,
            endpoint,
            request_params
        )

    async def _request(
        self,
        endpoint: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:

        async with self.semaphore:

            await self.rate_limiter.acquire()

            generation = (
                await self.circuit_breaker.before_request()
            )

            try:

                response = await self.client.get(
                    endpoint,
                    params=params
                )

                data = self._handle_response(response)

            except RetryableRateLimitError:

                await self.circuit_breaker.record_neutral(
                    generation
                )

                raise

            except (
                RetryableAPIError,
                httpx.TransportError
            ):

                await self.circuit_breaker.record_failure(
                    generation
                )

                raise

            except BaseException:

                await self.circuit_breaker.record_neutral(
                    generation
                )

                raise

            else:

                await self.circuit_breaker.record_success(
                    generation
                )

                return data

    def _handle_response(
        self,
        response: httpx.Response
    ) -> Dict[str, Any]:

        status = response.status_code

        if status in (401, 403):

            raise APIAuthenticationError(
                "Authentication failed"
            )

        if status == 429:

            raise RetryableRateLimitError(
                retry_after=parse_retry_after(
                    response.headers.get("Retry-After")
                )
            )

        if status in (500, 502, 503, 504):

            raise RetryableAPIError(
                f"Temporary HTTP error: {status}"
            )

        if not response.is_success:

            raise APIResponseError(
                f"HTTP error: {status}"
            )

        try:

            data = response.json()

        except ValueError:

            raise APIResponseError(
                "Invalid JSON response"
            ) from None

        if not isinstance(data, dict):

            raise APIResponseError(
                "Expected JSON object"
            )

        return data

    async def close(self) -> None:

        await self.client.aclose()

    async def __aenter__(self):

        return self

    async def __aexit__(
        self,
        exc_type,
        exc_value,
        traceback
    ):

        await self.close()