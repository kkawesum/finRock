from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import httpx

from tenacity import (
    Retrying,
    stop_after_attempt,
    wait_exponential_jitter,
    retry_if_exception_type
)

from src.exceptions import (
    APIAuthenticationError,
    APIRateLimitError,
    APIResponseError,
    RetryableAPIError
)


class BaseAPIClient(ABC):

    def __init__(
        self,
        base_url: str,
        timeout: int = 30,
        max_retries: int = 3
    ):

        self.max_retries = max_retries

        self.client = httpx.Client(
            base_url=base_url,
            timeout=httpx.Timeout(
                timeout,
                connect=5.0
            ),
            limits=httpx.Limits(
                max_connections=10,
                max_keepalive_connections=5
            )
        )

    @abstractmethod
    def get_auth_params(self) -> Dict[str, Any]:

        raise NotImplementedError

    def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        request_params = {
            **(params or {}),
            **self.get_auth_params()
        }

        retryer = Retrying(
            stop=stop_after_attempt(
                self.max_retries + 1
            ),
            wait=wait_exponential_jitter(
                initial=1,
                max=60
            ),
            retry=retry_if_exception_type(
                (
                    RetryableAPIError,
                    httpx.TransportError
                )
            ),
            reraise=True
        )

        return retryer(
            self._request,
            endpoint,
            request_params
        )

    def _request(
        self,
        endpoint: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:

        response = self.client.get(
            endpoint,
            params=params
        )

        if response.status_code in (401, 403):

            raise APIAuthenticationError(
                "API authentication or permission failure"
            )

        if response.status_code == 429:

            raise APIRateLimitError(
                "API rate limit exceeded"
            )

        if response.status_code in (
            500, 502, 503, 504
        ):

            raise RetryableAPIError(
                f"Temporary API error: "
                f"{response.status_code}"
            )

        if response.is_error:

            raise APIResponseError(
                f"HTTP error: {response.status_code}"
            )

        try:

            data = response.json()

        except ValueError:

            raise APIResponseError(
                "Invalid JSON response"
            ) from None

        if not isinstance(data, dict):

            raise APIResponseError(
                "Expected a JSON object"
            )

        return data

    def close(self) -> None:

        self.client.close()

    def __enter__(self):

        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback
    ):

        self.close()