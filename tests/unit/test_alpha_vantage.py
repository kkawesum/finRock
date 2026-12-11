import httpx
import respx

from src.config import Settings

from src.clients.alpha_vantage import (
    AlphaVantageClient
)


@respx.mock
def test_get_daily_prices():

    mock_data = {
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

    route = respx.get(
        "https://www.alphavantage.co/query"
    ).mock(
        return_value=httpx.Response(
            200,
            json=mock_data
        )
    )

    settings = Settings(
        api_key="test-key",
        api_base_url="https://www.alphavantage.co"
    )

    with AlphaVantageClient(settings) as client:

        result = client.get_daily_prices(
            "AAPL"
        )

    assert route.called

    assert result == mock_data