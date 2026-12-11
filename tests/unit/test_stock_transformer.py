from decimal import Decimal

from src.transformers.stock_transformer import (
    StockTransformer
)


def test_valid_stock_record():

    data = {
        "Time Series (Daily)": {
            "2026-12-10": {
                "1. open": "250.10",
                "2. high": "253.20",
                "3. low": "248.50",
                "4. close": "252.30",
                "5. volume": "45000000"
            }
        }
    }

    transformer = StockTransformer()

    valid, invalid = transformer.transform(
        data,
        "AAPL"
    )

    assert len(valid) == 1

    assert len(invalid) == 0

    assert valid[0].symbol == "AAPL"

    assert valid[0].close_price == Decimal(
        "252.30"
    )

    assert valid[0].volume == 45000000


def test_invalid_stock_record():

    data = {
        "Time Series (Daily)": {
            "2026-12-10": {
                "1. open": "250.10",
                "2. high": "253.20",
                "3. low": "248.50",
                "4. close": "invalid",
                "5. volume": "45000000"
            }
        }
    }

    transformer = StockTransformer()

    valid, invalid = transformer.transform(
        data,
        "AAPL"
    )

    assert len(valid) == 0

    assert len(invalid) == 1