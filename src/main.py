import asyncio

from src.config import get_settings

from src.clients.async_alpha_vantage import (
    AsyncAlphaVantageClient
)

from src.pipelines.stock_pipeline import (
    StockPipeline
)

from src.utils.logger import (
    configure_logging,
    get_logger
)


logger = get_logger(__name__)


async def main() -> int:

    settings = get_settings()

    configure_logging(settings.log_level)

    symbols = list(
        dict.fromkeys(settings.symbols)
    )

    if not symbols:

        logger.error("no_symbols_configured")

        return 1

    logger.info(
        "pipeline_started",
        symbol_count=len(symbols)
    )

    async with AsyncAlphaVantageClient(
        settings
    ) as client:

        pipeline = StockPipeline(
            settings,
            client
        )

        results = await asyncio.gather(
            *[
                pipeline.run(symbol)
                for symbol in symbols
            ]
        )

    successful = [
        result for result in results
        if result.status == "success"
    ]

    failed = [
        result for result in results
        if result.status == "failed"
    ]

    logger.info(
        "pipeline_completed",
        successful_symbols=len(successful),
        failed_symbols=len(failed),
        extracted_records=sum(
            r.extracted_records for r in results
        ),
        invalid_records=sum(
            r.invalid_records for r in results
        ),
        incremental_records=sum(
            r.incremental_records for r in results
        )
    )

    return 1 if failed else 0


if __name__ == "__main__":

    raise SystemExit(
        asyncio.run(main())
    )