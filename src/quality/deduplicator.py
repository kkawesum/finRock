from typing import List, Dict, Tuple
from datetime import date

from src.models.stock import StockPrice


class StockDeduplicator:

    def deduplicate(
        self,
        records: List[StockPrice]
    ) -> List[StockPrice]:

        unique_records: Dict[
            Tuple[str, date],
            StockPrice
        ] = {}

        for record in records:

            key = (
                record.symbol,
                record.trading_date
            )

            unique_records[key] = record

        return list(unique_records.values())