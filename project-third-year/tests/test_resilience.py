"""
test_resilience.py — Unit tests for Rate Limiter, Circuit Breaker, and Singleflight.
Run: pytest project-third-year/tests -v
"""

import asyncio
import time
import pytest

from app.utils.resilience import (
    CircuitBreaker,
    Singleflight,
    TokenBucketRateLimiter,
)


def test_circuit_breaker_opens_after_threshold():
    cb = CircuitBreaker(failure_threshold=3, recovery_timeout=0.2)
    assert cb.state == CircuitBreaker.CLOSED
    assert cb.allow_request() is True

    cb.record_failure()
    cb.record_failure()
    assert cb.state == CircuitBreaker.CLOSED

    # 3rd failure trips the breaker OPEN
    cb.record_failure()
    assert cb.state == CircuitBreaker.OPEN
    assert cb.allow_request() is False


def test_circuit_breaker_half_open_and_recovers():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.05)
    cb.record_failure()
    cb.record_failure()
    assert cb.state == CircuitBreaker.OPEN

    time.sleep(0.06)
    # After recovery_timeout, allows 1 probe request in HALF_OPEN
    assert cb.allow_request() is True
    assert cb.state == CircuitBreaker.HALF_OPEN

    cb.record_success()
    assert cb.state == CircuitBreaker.CLOSED
    assert cb.failure_count == 0


@pytest.mark.asyncio
async def test_singleflight_deduplicates_concurrent_calls():
    sf = Singleflight()
    executions = 0

    async def slow_fetch():
        nonlocal executions
        executions += 1
        await asyncio.sleep(0.05)
        return {"id": 27205, "title": "Inception"}

    results = await asyncio.gather(*[sf.do("movie:27205", slow_fetch) for _ in range(50)])
    assert executions == 1
    assert len(results) == 50
    assert all(r["id"] == 27205 for r in results)


@pytest.mark.asyncio
async def test_token_bucket_rate_limiter_allows_burst_and_throttles():
    limiter = TokenBucketRateLimiter(rate=20.0, capacity=5.0)
    start = time.monotonic()

    # 5 tokens available immediately, 6th must wait ~0.05s
    for _ in range(6):
        await limiter.acquire()

    elapsed = time.monotonic() - start
    assert elapsed >= 0.03
