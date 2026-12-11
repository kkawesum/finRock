from typing import Any, Dict

from src.clients.alpha_vantage import (
    AlphaVantageClient
)

from src.utils.logger import get_logger


logger = get_logger(__name__)


class StockExtractor:

    def __init__(
        self,
        client: AlphaVantageClient
    ):

        self.client = client

    def extract(
        self,
        symbol: str
    ) -> Dict[str, Any]:

        logger.info(
            "stock_extraction_started",
            symbol=symbol
        )

        data = self.client.get_daily_prices(
            symbol
        )

        record_count = len(
            data["Time Series (Daily)"]
        )

        logger.info(
            "stock_extraction_completed",
            symbol=symbol,
            record_count=record_count
        )

        return data