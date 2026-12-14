from typing import Any, Dict

from src.clients.async_base_client import (
    AsyncBaseAPIClient
)

from src.exceptions import (
    APIRateLimitError,
    APIResponseError
)


class AsyncAlphaVantageClient(AsyncBaseAPIClient):

    def get_auth_params(self) -> Dict[str, Any]:

        return {
            "apikey": (
                self.settings.api_key.get_secret_value()
            )
        }

    async def get_daily_prices(
        self,
        symbol: str
    ) -> Dict[str, Any]:

        data = await self.get(
            endpoint="/query",
            params={
                "function": "TIME_SERIES_DAILY",
                "symbol": symbol,
                "outputsize": "compact"
            }
        )

        if "Note" in data:

            raise APIRateLimitError(
                "Provider quota exceeded"
            )

        if "Information" in data:

            raise APIResponseError(
                "Provider returned an informational response"
            )

        if "Error Message" in data:

            raise APIResponseError(
                f"Invalid request for {symbol}"
            )

        time_series = data.get(
            "Time Series (Daily)"
        )

        if not isinstance(time_series, dict):

            raise APIResponseError(
                f"Invalid time series for {symbol}"
            )

        return data