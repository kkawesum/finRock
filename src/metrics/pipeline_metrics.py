from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class PipelineMetrics:

    symbol: str

    extracted_records: int = 0

    valid_records: int = 0

    invalid_records: int = 0

    duplicate_records: int = 0

    incremental_records: int = 0

    partitions_written: int = 0

    execution_seconds: float = 0.0

    status: str = "pending"

    error: Optional[str] = None

    def to_dict(self):

        return asdict(self)