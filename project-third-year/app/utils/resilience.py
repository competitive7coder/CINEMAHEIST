"""
resilience.py — Rate Limiter & Circuit Breaker for external API calls (TMDB).

1. TokenBucketRateLimiter:
   Proactively caps outgoing requests (e.g., 35 req/sec) so we stay safely
   below TMDB's ~40-50 req/sec limit instead of triggering 429 bans.

2. CircuitBreaker (CLOSED -> OPEN -> HALF_OPEN):
   If TMDB fails/rate-limits `failure_threshold` times consecutively, the circuit
   opens for `recovery_timeout` seconds and fails fast instead of hanging
   requests on 20s timeouts. After recovery_timeout, it allows a probe request
   (HALF_OPEN) to test if TMDB has recovered.
"""

import asyncio
import time


class TokenBucketRateLimiter:
    """Async token-bucket rate limiter."""

    def __init__(self, rate: float = 35.0, capacity: float = 35.0):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        while True:
            async with self._lock:
                now = time.monotonic()
                elapsed = now - self.last_refill
                self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
                self.last_refill = now

                if self.tokens >= 1.0:
                    self.tokens -= 1.0
                    return

                wait_time = (1.0 - self.tokens) / self.rate

            await asyncio.sleep(wait_time)


class CircuitBreakerOpenError(Exception):
    """Raised when the circuit breaker is OPEN and failing fast."""


class CircuitBreaker:
    """3-state Circuit Breaker: CLOSED -> OPEN -> HALF_OPEN."""

    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 30.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.state = self.CLOSED
        self.failure_count = 0
        self.opened_at: float = 0.0

    def allow_request(self) -> bool:
        if self.state == self.CLOSED:
            return True
        if self.state == self.OPEN:
            if time.monotonic() - self.opened_at >= self.recovery_timeout:
                self.state = self.HALF_OPEN
                return True
            return False
        # HALF_OPEN: allow probe request
        return True

    def record_success(self) -> None:
        self.failure_count = 0
        self.state = self.CLOSED

    def record_failure(self) -> None:
        self.failure_count += 1
        if self.state == self.HALF_OPEN or self.failure_count >= self.failure_threshold:
            self.state = self.OPEN
            self.opened_at = time.monotonic()


class Singleflight:
    """
    Request Coalescing (Singleflight):
    If 1,000 concurrent callers request the same uncached key at once,
    only 1 underlying coroutine executes and all 1,000 share its result.
    """

    def __init__(self):
        self._inflight: dict[str, asyncio.Future] = {}

    async def do(self, key: str, coro_fn):
        if key in self._inflight:
            return await self._inflight[key]

        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self._inflight[key] = future
        try:
            result = await coro_fn()
            if not future.done():
                future.set_result(result)
            return result
        except BaseException as exc:
            if not future.done():
                future.set_exception(exc)
            raise
        finally:
            self._inflight.pop(key, None)
