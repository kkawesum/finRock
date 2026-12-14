import pytest

from src.exceptions import CircuitOpenError

from src.resilience.circuit_breaker import (
    CircuitBreaker,
    CircuitState
)


@pytest.mark.asyncio
async def test_circuit_opens():

    breaker = CircuitBreaker(
        failure_threshold=2,
        recovery_timeout=60
    )

    for _ in range(2):

        generation = await breaker.before_request()

        await breaker.record_failure(generation)

    assert breaker.state == CircuitState.OPEN

    with pytest.raises(CircuitOpenError):

        await breaker.before_request()


@pytest.mark.asyncio
async def test_stale_success_is_ignored():

    breaker = CircuitBreaker(
        failure_threshold=1
    )

    request_a = await breaker.before_request()

    request_b = await breaker.before_request()

    await breaker.record_failure(request_b)

    await breaker.record_success(request_a)

    assert breaker.state == CircuitState.OPEN