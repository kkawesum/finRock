from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Optional

import httpx

from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter
)

from src.exceptions import (
    RetryableAPIError,
    RetryableRateLimitError
)


def parse_retry_after(
    value: Optional[str]
) -> Optional[float]:

    if not value:
        return None

    try:
        return max(0.0, float(value))

    except ValueError:
        pass

    try:
        retry_time = parsedate_to_datetime(value)

        if retry_time.tzinfo is None:
            retry_time = retry_time.replace(
                tzinfo=timezone.utc
            )

        now = datetime.now(timezone.utc)

        return max(
            0.0,
            (retry_time - now).total_seconds()
        )

    except (ValueError, TypeError, OverflowError):
        return None


class RetryPolicy:

    def __init__(self, max_retries: int = 3):

        self.max_retries = max_retries

        self.backoff = wait_exponential_jitter(
            initial=1,
            max=60,
            jitter=1
        )

    def calculate_wait(self, retry_state):

        delay = self.backoff(retry_state)

        exception = retry_state.outcome.exception()

        if isinstance(
            exception,
            RetryableRateLimitError
        ):

            if exception.retry_after is not None:

                return max(
                    delay,
                    exception.retry_after
                )

        return delay

    def create(self) -> AsyncRetrying:

        return AsyncRetrying(
            stop=stop_after_attempt(
                self.max_retries + 1
            ),
            wait=self.calculate_wait,
            retry=retry_if_exception_type((
                RetryableAPIError,
                httpx.TransportError
            )),
            reraise=True
        )