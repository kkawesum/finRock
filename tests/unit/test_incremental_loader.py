from datetime import date
from decimal import Decimal

import pyarrow.parquet as pq

from src.models.stock import StockPrice

from src.loaders.incremental_loader import (
    IncrementalParquetLoader
)


def test_idempotent_storage(tmp_path):

    loader = IncrementalParquetLoader(
        str(tmp_path)
    )

    record = StockPrice(
        symbol="AAPL",
        trading_date=date(2026, 12, 10),
        open_price=Decimal("250"),
        high_price=Decimal("255"),
        low_price=Decimal("248"),
        close_price=Decimal("252"),
        volume=100000
    )

    loader.load([record])

    files = loader.load([record])

    table = pq.ParquetFile(
        files[0]
    ).read()

    assert table.num_rows == 1


def test_existing_record_is_updated(tmp_path):

    loader = IncrementalParquetLoader(
        str(tmp_path)
    )

    record = StockPrice(
        symbol="AAPL",
        trading_date=date(2026, 12, 10),
        open_price=Decimal("250"),
        high_price=Decimal("255"),
        low_price=Decimal("248"),
        close_price=Decimal("252"),
        volume=100000
    )

    loader.load([record])

    updated = record.model_copy(
        update={
            "close_price": Decimal("254")
        }
    )

    files = loader.load([updated])

    rows = pq.ParquetFile(
        files[0]
    ).read().to_pylist()

    assert len(rows) == 1

    assert rows[0]["close_price"] == Decimal("254")