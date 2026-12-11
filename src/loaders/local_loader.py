import json
import re

from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict
from uuid import uuid4

from src.exceptions import DataStorageError
from src.utils.logger import get_logger


logger = get_logger(__name__)


class LocalLoader:

    def __init__(
        self,
        base_path: str = "data/raw"
    ):

        self.base_path = Path(base_path)

    def load(
        self,
        data: Dict[str, Any],
        symbol: str
    ) -> Path:

        symbol = symbol.upper()

        if not re.fullmatch(
            r"[A-Z0-9._-]+",
            symbol
        ) or symbol in (".", ".."):

            raise DataStorageError(
                "Invalid stock symbol"
            )

        now = datetime.now(timezone.utc)

        directory = (
            self.base_path
            / f"symbol={symbol}"
            / f"year={now.year}"
            / f"month={now.month:02d}"
            / f"day={now.day:02d}"
        )

        filename = (
            f"{now.strftime('%H%M%S')}_"
            f"{uuid4().hex}.json"
        )

        file_path = directory / filename

        temp_path = file_path.with_suffix(".tmp")

        try:

            directory.mkdir(
                parents=True,
                exist_ok=True
            )

            with temp_path.open(
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    data,
                    file,
                    indent=4
                )

            temp_path.replace(file_path)

        except (OSError, TypeError, ValueError):

            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass

            raise DataStorageError(
                f"Failed to store data for {symbol}"
            ) from None

        logger.info(
            "raw_data_saved",
            symbol=symbol,
            file_path=str(file_path)
        )

        return file_path