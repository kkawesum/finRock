import sqlite3

from pathlib import Path
from typing import Optional
from datetime import datetime, timezone
from contextlib import closing


class CheckpointManager:

    def __init__(
        self,
        database_path: str = "data/state/checkpoints.db"
    ):

        self.database_path = database_path

        Path(database_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._initialize()

    def _initialize(self) -> None:

        with closing(
            sqlite3.connect(self.database_path)
        ) as conn:

            with conn:

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS checkpoints (
                        source TEXT NOT NULL,
                        entity TEXT NOT NULL,
                        watermark TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        PRIMARY KEY (source, entity)
                    )
                """)

    def get(
        self,
        source: str,
        entity: str
    ) -> Optional[str]:

        with closing(
            sqlite3.connect(self.database_path)
        ) as conn:

            result = conn.execute(
                """
                SELECT watermark
                FROM checkpoints
                WHERE source = ? AND entity = ?
                """,
                (source, entity)
            ).fetchone()

        return result[0] if result else None

    def save(
        self,
        source: str,
        entity: str,
        watermark: str
    ) -> None:

        now = datetime.now(
            timezone.utc
        ).isoformat()

        with closing(
            sqlite3.connect(self.database_path)
        ) as conn:

            with conn:

                conn.execute("""
                    INSERT INTO checkpoints (
                        source,
                        entity,
                        watermark,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(source, entity)
                    DO UPDATE SET
                        watermark = excluded.watermark,
                        updated_at = excluded.updated_at
                """, (
                    source,
                    entity,
                    watermark,
                    now
                ))