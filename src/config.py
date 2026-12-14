from functools import lru_cache
from typing import List

from pydantic import SecretStr, Field
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict
)


class Settings(BaseSettings):

    api_key: SecretStr

    api_base_url: str = "https://www.alphavantage.co"

    api_timeout: int = Field(
        default=30,
        gt=0
    )

    api_max_retries: int = Field(
        default=3,
        ge=1
    )

    stock_symbols: str = "AAPL"

    raw_data_path: str = "data/raw"

    processed_data_path: str = "data/processed"

    quarantine_data_path: str = "data/quarantine"

    log_level: str = "INFO"

    environment: str = "development"

    api_requests_per_minute: int = Field(
        default=5,
        gt=0
    )

    api_bucket_capacity: int = Field(
        default=1,
        ge=1
    )

    max_concurrent_requests: int = Field(
        default=3,
        ge=1
    )

    circuit_failure_threshold: int = Field(
        default=5,
        ge=1
    )

    circuit_recovery_timeout: int = Field(
        default=60,
        gt=0
    )

    checkpoint_db_path: str = (
        "data/state/checkpoints.db"
    )

    incremental_overlap_days: int = Field(
        default=3,
        ge=0
    )

    data_quality_threshold: float = Field(
        default=95.0,
        ge=0,
        le=100
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def symbols(self) -> List[str]:

        return [
            symbol.strip().upper()
            for symbol in self.stock_symbols.split(",")
            if symbol.strip()
        ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:

    return Settings()