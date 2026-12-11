from pathlib import Path
from typing import List
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq

from src.models.stock import StockPrice
from src.exceptions import DataStorageError


class ParquetLoader:

    def __init__(
        self,
        base_path: str = "data/processed"
    ):

        self.base_path = Path(base_path)

    def load(
        self,
        records: List[StockPrice]
    ) -> Path:

        if not records:

            raise DataStorageError(
                "No records to store"
            )

        self.base_path.mkdir(
            parents=True,
            exist_ok=True
        )

        rows = [
            record.model_dump()
            for record in records
        ]

        schema = pa.schema([
            ("symbol", pa.string()),
            ("trading_date", pa.date32()),
            ("open_price", pa.decimal128(20, 8)),
            ("high_price", pa.decimal128(20, 8)),
            ("low_price", pa.decimal128(20, 8)),
            ("close_price", pa.decimal128(20, 8)),
            ("volume", pa.int64())
        ])

        table = pa.Table.from_pylist(
            rows,
            schema=schema
        )

        file_path = (
            self.base_path
            / f"stock_prices_{uuid4().hex}.parquet"
        )

        pq.write_table(
            table,
            file_path,
            compression="snappy"
        )

        return file_path