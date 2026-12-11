from typing import Any, Dict, List, Tuple

from pydantic import ValidationError

from src.models.stock import StockPrice
from src.utils.logger import get_logger


logger = get_logger(__name__)


class StockTransformer:

    def transform(
        self,
        data: Dict[str, Any],
        symbol: str
    ) -> Tuple[
        List[StockPrice],
        List[Dict[str, Any]]
    ]:

        valid_records = []
        invalid_records = []

        time_series = data["Time Series (Daily)"]

        for trading_date, values in time_series.items():

            try:

                record = StockPrice(
                    symbol=symbol,
                    trading_date=trading_date,
                    open_price=values["1. open"],
                    high_price=values["2. high"],
                    low_price=values["3. low"],
                    close_price=values["4. close"],
                    volume=values["5. volume"]
                )

                valid_records.append(record)

            except (ValidationError, KeyError, TypeError):

                invalid_records.append({
                    "symbol": symbol,
                    "trading_date": trading_date,
                    "raw_record": values,
                    "reason": "Invalid stock record"
                })

                logger.warning(
                    "invalid_stock_record",
                    symbol=symbol,
                    trading_date=trading_date
                )

        logger.info(
            "transformation_completed",
            symbol=symbol,
            valid_count=len(valid_records),
            invalid_count=len(invalid_records)
        )

        return valid_records, invalid_records