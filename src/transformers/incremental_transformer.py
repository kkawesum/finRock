from datetime import date, timedelta
from typing import List, Optional

from src.models.stock import StockPrice


class IncrementalTransformer:

    def filter_records(
        self,
        records: List[StockPrice],
        watermark: Optional[str],
        overlap_days: int = 3
    ) -> List[StockPrice]:

        if overlap_days < 0:
            raise ValueError("Invalid overlap")

        if watermark is None:
            return records

        cutoff = (
            date.fromisoformat(watermark)
            - timedelta(days=overlap_days)
        )

        return [
            record
            for record in records
            if record.trading_date >= cutoff
        ]