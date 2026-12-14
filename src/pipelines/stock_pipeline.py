import asyncio
import time

from datetime import date

from src.config import Settings

from src.clients.async_alpha_vantage import (
    AsyncAlphaVantageClient
)

from src.loaders.local_loader import LocalLoader

from src.loaders.incremental_loader import (
    IncrementalParquetLoader
)

from src.transformers.stock_transformer import (
    StockTransformer
)

from src.transformers.incremental_transformer import (
    IncrementalTransformer
)

from src.state.checkpoint_manager import (
    CheckpointManager
)

from src.quality.deduplicator import (
    StockDeduplicator
)

from src.quality.data_quality import (
    DataQualityReport
)

from src.metrics.pipeline_metrics import (
    PipelineMetrics
)

from src.exceptions import DataQualityError
from src.utils.logger import get_logger


logger = get_logger(__name__)


class StockPipeline:

    SOURCE = "alpha_vantage"

    def __init__(
        self,
        settings: Settings,
        client: AsyncAlphaVantageClient
    ):

        self.settings = settings
        self.client = client

        self.raw_loader = LocalLoader(
            settings.raw_data_path
        )

        self.quarantine_loader = LocalLoader(
            settings.quarantine_data_path
        )

        self.silver_loader = IncrementalParquetLoader(
            settings.processed_data_path
        )

        self.transformer = StockTransformer()

        self.incremental_transformer = (
            IncrementalTransformer()
        )

        self.deduplicator = StockDeduplicator()

        self.checkpoints = CheckpointManager(
            settings.checkpoint_db_path
        )

    async def run(
        self,
        symbol: str
    ) -> PipelineMetrics:

        started_at = time.monotonic()

        metrics = PipelineMetrics(symbol=symbol)

        try:

            raw_data = await self.client.get_daily_prices(
                symbol
            )

            # Offload blocking filesystem and SQLite work.
            await asyncio.to_thread(
                self._process_data,
                symbol,
                raw_data,
                metrics
            )

            metrics.status = "success"

        except Exception as error:

            metrics.status = "failed"

            # Avoid logging URLs containing API keys.
            metrics.error = type(error).__name__

        finally:

            metrics.execution_seconds = round(
                time.monotonic() - started_at,
                3
            )

            logger.info(
                "symbol_pipeline_completed",
                **metrics.to_dict()
            )

        return metrics

    def _process_data(
        self,
        symbol,
        raw_data,
        metrics
    ):

        # 1. Persist raw data.

        self.raw_loader.load(raw_data, symbol)

        metrics.extracted_records = len(
            raw_data["Time Series (Daily)"]
        )

        # 2. Validate and transform.

        valid, invalid = self.transformer.transform(
            raw_data,
            symbol
        )

        metrics.valid_records = len(valid)
        metrics.invalid_records = len(invalid)

        # 3. Quarantine invalid records.

        if invalid:

            self.quarantine_loader.load(
                {"records": invalid},
                symbol
            )

        # 4. Deduplicate.

        unique_records = self.deduplicator.deduplicate(
            valid
        )

        metrics.duplicate_records = (
            len(valid) - len(unique_records)
        )

        # 5. Enforce data quality.

        quality = DataQualityReport(
            total_records=metrics.extracted_records,
            valid_records=len(valid),
            invalid_records=len(invalid),
            duplicate_records=metrics.duplicate_records
        )

        if not quality.passed(
            self.settings.data_quality_threshold
        ):

            raise DataQualityError(
                "Quality threshold not satisfied"
            )

        # 6. Retrieve checkpoint.

        watermark = self.checkpoints.get(
            self.SOURCE,
            symbol
        )

        # 7. Filter incremental records.

        incremental = (
            self.incremental_transformer.filter_records(
                unique_records,
                watermark,
                self.settings.incremental_overlap_days
            )
        )

        metrics.incremental_records = len(incremental)

        if not incremental:
            return

        # 8. Persist Silver data.

        files = self.silver_loader.load(
            incremental
        )

        metrics.partitions_written = len(files)

        # 9. Advance checkpoint after successful writes.
        # Hold the watermark when invalid records exist.

        if invalid:
            return

        latest_date = max(
            record.trading_date
            for record in incremental
        )

        if watermark:

            latest_date = max(
                latest_date,
                date.fromisoformat(watermark)
            )

        self.checkpoints.save(
            source=self.SOURCE,
            entity=symbol,
            watermark=latest_date.isoformat()
        )