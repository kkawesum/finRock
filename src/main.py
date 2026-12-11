from src.config import get_settings

from src.clients.alpha_vantage import (
    AlphaVantageClient
)

from src.extractors.stock_extractor import (
    StockExtractor
)

from src.transformers.stock_transformer import (
    StockTransformer
)

from src.loaders.local_loader import LocalLoader

from src.loaders.parquet_loader import (
    ParquetLoader
)

from src.exceptions import PipelineError

from src.utils.logger import (
    configure_logging,
    get_logger
)


logger = get_logger(__name__)


def main() -> None:

    settings = get_settings()

    configure_logging(settings.log_level)

    raw_loader = LocalLoader(
        settings.raw_data_path
    )

    quarantine_loader = LocalLoader(
        settings.quarantine_data_path
    )

    parquet_loader = ParquetLoader(
        settings.processed_data_path
    )

    transformer = StockTransformer()

    failed_symbols = []

    logger.info("pipeline_started")

    with AlphaVantageClient(settings) as client:

        extractor = StockExtractor(client)

        for symbol in settings.symbols:

            try:

                # Extract
                raw_data = extractor.extract(
                    symbol
                )

                # Bronze layer
                raw_loader.load(
                    raw_data,
                    symbol
                )

                # Transform
                valid, invalid = transformer.transform(
                    raw_data,
                    symbol
                )

                # Quarantine invalid records
                if invalid:

                    quarantine_loader.load(
                        {"records": invalid},
                        symbol
                    )

                # Silver layer
                if valid:

                    file_path = parquet_loader.load(
                        valid
                    )

                    logger.info(
                        "processed_data_saved",
                        symbol=symbol,
                        file_path=str(file_path)
                    )

                else:

                    failed_symbols.append(symbol)

            except PipelineError as error:

                failed_symbols.append(symbol)

                logger.error(
                    "symbol_processing_failed",
                    symbol=symbol,
                    error_type=type(error).__name__
                )

            except Exception as error:

                failed_symbols.append(symbol)

                logger.error(
                    "unexpected_pipeline_error",
                    symbol=symbol,
                    error_type=type(error).__name__
                )

    if failed_symbols:

        logger.error(
            "pipeline_failed",
            failed_symbols=failed_symbols
        )

        raise SystemExit(1)

    logger.info("pipeline_completed")


if __name__ == "__main__":

    main()