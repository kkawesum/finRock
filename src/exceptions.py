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