import asyncio
import time

from enum import Enum
from typing import Optional

from src.exceptions import CircuitOpenError


class CircuitState(Enum):

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60
    ):

        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.opened_at: Optional[float] = None

        self.generation = 0
        self.lock = asyncio.Lock()

    async def before_request(self) -> int:

        async with self.lock:

            if self.state == CircuitState.OPEN:

                elapsed = (
                    time.monotonic() - self.opened_at
                )

                if elapsed < self.recovery_timeout:

                    raise CircuitOpenError(
                        "Circuit is open"
                    )

                self.state = CircuitState.HALF_OPEN
                self.generation += 1

                return self.generation

            if self.state == CircuitState.HALF_OPEN:

                raise CircuitOpenError(
                    "Recovery request in progress"
                )

            return self.generation

    async def record_success(
        self,
        generation: int
    ) -> None:

        async with self.lock:

            if generation != self.generation:
                return

            if self.state == CircuitState.HALF_OPEN:
                self.generation += 1

            self.state = CircuitState.CLOSED
            self.failure_count = 0
            self.opened_at = None

    async def record_failure(
        self,
        generation: int
    ) -> None:

        async with self.lock:

            if generation != self.generation:
                return

            self.failure_count += 1

            if (
                self.state == CircuitState.HALF_OPEN
                or self.failure_count >=
                self.failure_threshold
            ):

                self._open()

    async def record_neutral(
        self,
        generation: int
    ) -> None:

        async with self.lock:

            if generation != self.generation:
                return

            if self.state == CircuitState.HALF_OPEN:
                self._open()

    def _open(self) -> None:

        self.state = CircuitState.OPEN
        self.opened_at = time.monotonic()
        self.generation += 1