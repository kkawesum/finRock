

class PipelineError(Exception):
    """Base pipeline exception."""


class APIError(PipelineError):
    """General API exception."""


class APIAuthenticationError(APIError):
    """Authentication failure."""


class APIRateLimitError(APIError):
    """API rate limit exceeded."""


class APIResponseError(APIError):
    """Unexpected API response."""


class RetryableAPIError(APIError):
    """Temporary API failure."""


class DataValidationError(PipelineError):
    """Data validation failure."""


class DataStorageError(PipelineError):
    """Data storage failure."""

from typing import Optional


class CircuitOpenError(APIError):
    """Circuit breaker is preventing requests."""


class RetryableRateLimitError(RetryableAPIError):

    def __init__(
        self,
        retry_after: Optional[float] = None
    ):
        super().__init__("Temporary API rate limit")
        self.retry_after = retry_after


class DataQualityError(PipelineError):
    """Data quality threshold was not satisfied."""