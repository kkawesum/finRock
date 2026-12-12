from dataclasses import dataclass


@dataclass
class DataQualityReport:

    total_records: int
    valid_records: int
    invalid_records: int
    duplicate_records: int

    @property
    def validity_percentage(self) -> float:

        if self.total_records == 0:
            return 0.0

        return (
            self.valid_records
            / self.total_records
        ) * 100

    def passed(
        self,
        threshold: float = 95.0
    ) -> bool:

        return (
            self.total_records > 0
            and self.validity_percentage >= threshold
        )