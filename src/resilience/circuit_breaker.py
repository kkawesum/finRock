import time
from enum import Enum
from typing import Optional


class CircuitState(Enum):

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(Exception):
    pass


class CircuitBreaker:

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60
    ):

        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self.failure_count = 0
        self.state = CircuitState.CLOSED

        self.opened_at: Optional[float] = None

    def before_request(self) -> None:

        if self.state == CircuitState.HALF_OPEN:
            raise CircuitOpenError(
                "Trial request already in progress"
            )

        if self.state == CircuitState.OPEN:

            elapsed = (
                time.monotonic() - self.opened_at
            )

            if elapsed >= self.recovery_timeout:

                self.state = CircuitState.HALF_OPEN

            else:

                raise CircuitOpenError(
                    "Circuit breaker is open"
                )

    def record_success(self) -> None:

        self.failure_count = 0
        self.opened_at = None
        self.state = CircuitState.CLOSED

    def record_failure(self) -> None:

        self.failure_count += 1

        if (
            self.state == CircuitState.HALF_OPEN
            or self.failure_count >= self.failure_threshold
        ):

            self.state = CircuitState.OPEN
            self.opened_at = time.monotonic()