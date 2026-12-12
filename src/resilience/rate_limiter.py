import asyncio
import time


class TokenBucketRateLimiter:

    def __init__(
        self,
        rate: float,
        capacity: int = 1
    ):
        if rate <= 0 or capacity < 1:
            raise ValueError("Invalid rate limit")

        self.rate = rate
        self.capacity = capacity
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()
        self.lock = asyncio.Lock()

    def _refill(self) -> None:

        now = time.monotonic()
        elapsed = now - self.last_refill

        self.tokens = min(
            self.capacity,
            self.tokens + elapsed * self.rate
        )

        self.last_refill = now

    async def acquire(self) -> None:

        while True:

            async with self.lock:

                self._refill()

                if self.tokens >= 1:

                    self.tokens -= 1
                    return

                wait_time = (
                    1 - self.tokens
                ) / self.rate

            await asyncio.sleep(wait_time)