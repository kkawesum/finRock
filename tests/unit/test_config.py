from src.config import Settings


def test_symbols_are_normalized_and_empty_entries_ignored():
    settings = Settings(
        api_key="test-key",
        stock_symbols=" aapl, msft, ,GOOG "
    )

    assert settings.symbols == ["AAPL", "MSFT", "GOOG"]
    assert settings.checkpoint_db_path == "data/state/checkpoints.db"
