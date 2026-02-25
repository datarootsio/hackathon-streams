"""Async token-bucket rate limiter."""

from __future__ import annotations

import asyncio
import time


class TokenBucketRateLimiter:
    """
    Async token-bucket rate limiter.

    Usage:
        limiter = TokenBucketRateLimiter(rate=1.0, capacity=10.0)
        await limiter.acquire()   # blocks until a token is available
    """

    def __init__(self, rate: float, capacity: float | None = None) -> None:
        """
        Args:
            rate: Tokens added per second.
            capacity: Maximum tokens in bucket (defaults to `rate`).
        """
        self.rate = rate
        self.capacity = capacity if capacity is not None else rate
        self._tokens = self.capacity
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: float = 1.0) -> None:
        """Wait until `tokens` tokens are available, then consume them."""
        async with self._lock:
            while True:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return
                # How long until we have enough tokens?
                deficit = tokens - self._tokens
                wait_time = deficit / self.rate
                await asyncio.sleep(wait_time)

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        added = elapsed * self.rate
        self._tokens = min(self.capacity, self._tokens + added)
        self._last_refill = now
