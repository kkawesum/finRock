from typing import Any, Dict

from src.clients.base_client import BaseAPIClient
from src.config import Settings

from src.exceptions import (
    APIRateLimitError,
    APIResponseError
)


class AlphaVantageClient(BaseAPIClient):

    def __init__(self, settings: Settings):

        self.settings = settings

        super().__init__(
            base_url=settings.api_base_url,
            timeout=settings.api_timeout,
            max_retries=settings.api_max_retries
        )

    def get_auth_params(self) -> Dict[str, Any]:

        return {
            "apikey": (
                self.settings.api_key.get_secret_value()
            )
        }

    def get_daily_prices(
        self,
        symbol: str
    ) -> Dict[str, Any]:

        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "outputsize": "compact"
        }

        data = self.get(
            endpoint="/query",
            params=params
        )

        if "Note" in data:

            raise APIRateLimitError(
                "Alpha Vantage quota exceeded"
            )

        if "Information" in data:

            raise APIResponseError(
                "Alpha Vantage returned an informational "
                "response instead of stock data"
            )

        if "Error Message" in data:

            raise APIResponseError(
                f"Invalid request for {symbol}"
            )

        if "Time Series (Daily)" not in data:

            raise APIResponseError(
                f"Missing time series for {symbol}"
            )

        return data