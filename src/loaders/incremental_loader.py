import re

from collections import defaultdict
from pathlib import Path
from typing import List
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq

from src.models.stock import StockPrice


STOCK_SCHEMA = pa.schema([
    ("symbol", pa.string()),
    ("trading_date", pa.date32()),
    ("open_price", pa.decimal128(20, 8)),
    ("high_price", pa.decimal128(20, 8)),
    ("low_price", pa.decimal128(20, 8)),
    ("close_price", pa.decimal128(20, 8)),
    ("volume", pa.int64())
])


class IncrementalParquetLoader:

    def __init__(
        self,
        base_path: str = "data/processed"
    ):

        self.base_path = Path(base_path)

    def load(
        self,
        records: List[StockPrice]
    ) -> List[Path]:

        partitions = defaultdict(list)

        for record in records:

            if not re.fullmatch(
                r"[A-Z0-9._-]+",
                record.symbol
            ):

                raise ValueError("Invalid stock symbol")

            key = (
                record.symbol,
                record.trading_date.year,
                record.trading_date.month
            )

            partitions[key].append(record)

        written_files = []

        for key, partition_records in partitions.items():

            symbol, year, month = key

            directory = (
                self.base_path
                / f"symbol={symbol}"
                / f"year={year}"
                / f"month={month:02d}"
            )

            directory.mkdir(
                parents=True,
                exist_ok=True
            )

            file_path = directory / "prices.parquet"

            existing_rows = []

            if file_path.exists():

                existing_rows = (
                    pq.ParquetFile(file_path)
                    .read()
                    .to_pylist()
                )

            merged = {
                (row["symbol"], row["trading_date"]): row
                for row in existing_rows
            }

            for record in partition_records:

                row = record.model_dump()

                key = (
                    row["symbol"],
                    row["trading_date"]
                )

                merged[key] = row

            rows = sorted(
                merged.values(),
                key=lambda row: row["trading_date"]
            )

            table = pa.Table.from_pylist(
                rows,
                schema=STOCK_SCHEMA
            )

            temp_path = directory / (
                f".{uuid4().hex}.tmp"
            )

            try:

                pq.write_table(
                    table,
                    temp_path,
                    compression="snappy"
                )

                temp_path.replace(file_path)

            finally:

                temp_path.unlink(missing_ok=True)

            written_files.append(file_path)

        return written_files