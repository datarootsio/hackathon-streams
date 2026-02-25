"""Abstract base classes and shared types for all stream sources."""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import AsyncGenerator, Callable, Generic, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class StreamError(Exception):
    """Raised when a stream encounters a non-recoverable error."""


@dataclass(frozen=True)
class StreamEvent(Generic[T]):
    """Wrapper for every event emitted by a stream."""

    source: str
    received_at: datetime
    payload: T


class BaseStream(ABC, Generic[T]):
    """
    Abstract base for all stream sources.

    Subclasses implement `_iter_events()` which yields typed payloads.
    The base class handles:
    - Lifecycle (start / stop)
    - Async iteration via an internal queue
    - Callback fan-out
    - Exponential backoff reconnection
    """

    source_name: str = "base"
    _backoff_base: float = 1.0
    _backoff_cap: float = 60.0

    def __init__(self) -> None:
        self._queue: asyncio.Queue[StreamEvent[T]] = asyncio.Queue()
        self._callbacks: list[Callable[[StreamEvent[T]], asyncio.coroutines]] = []
        self._running = False
        self._task: asyncio.Task | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def on_event(self, callback: Callable[[StreamEvent[T]], asyncio.coroutines]) -> None:
        """Register an async callback. Called for every event."""
        self._callbacks.append(callback)

    async def start(self) -> None:
        """Start the stream background task."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop(), name=f"{self.source_name}-loop")

    async def stop(self) -> None:
        """Stop the stream and cancel the background task."""
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    def __aiter__(self):
        return self

    async def __anext__(self) -> StreamEvent[T]:
        if not self._running and self._queue.empty():
            raise StopAsyncIteration
        return await self._queue.get()

    # ------------------------------------------------------------------
    # Internal machinery
    # ------------------------------------------------------------------

    async def _run_loop(self) -> None:
        """Reconnect loop with exponential backoff."""
        delay = self._backoff_base
        while self._running:
            try:
                async for payload in self._iter_events():
                    if not self._running:
                        return
                    event = StreamEvent(
                        source=self.source_name,
                        received_at=datetime.now(timezone.utc),
                        payload=payload,
                    )
                    await self._queue.put(event)
                    for cb in self._callbacks:
                        try:
                            await cb(event)
                        except Exception:
                            logger.exception("Callback raised an exception")
                # _iter_events exhausted without error — stream ended cleanly
                if self._running:
                    logger.info("%s: stream ended, reconnecting in %.1fs", self.source_name, delay)
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, self._backoff_cap)
            except asyncio.CancelledError:
                return
            except Exception:
                logger.exception(
                    "%s: unexpected error, reconnecting in %.1fs", self.source_name, delay
                )
                await asyncio.sleep(delay)
                delay = min(delay * 2, self._backoff_cap)
            else:
                delay = self._backoff_base  # reset on clean reconnect

    @abstractmethod
    async def _iter_events(self) -> AsyncGenerator[T, None]:
        """Yield raw payloads. Raise to trigger backoff reconnect."""
        ...


class PollingStream(BaseStream[T]):
    """
    Base for HTTP polling sources.

    Subclasses implement:
    - `_fetch_batch()` — returns a list of raw items from one HTTP request
    - `_item_id(item)` — returns a unique string ID for deduplication
    """

    poll_interval: float = 60.0
    _dedup_max: int = 10_000

    def __init__(self) -> None:
        super().__init__()
        self._seen: deque[str] = deque()
        self._seen_set: set[str] = set()

    async def _iter_events(self) -> AsyncGenerator[T, None]:
        while True:
            batch = await self._fetch_batch()
            for item in batch:
                item_id = self._item_id(item)
                if item_id not in self._seen_set:
                    self._seen_set.add(item_id)
                    self._seen.append(item_id)
                    if len(self._seen) > self._dedup_max:
                        oldest = self._seen.popleft()
                        self._seen_set.discard(oldest)
                    yield item
            await asyncio.sleep(self.poll_interval)

    @abstractmethod
    async def _fetch_batch(self) -> list[T]:
        """Fetch one batch of items from the remote source."""
        ...

    @abstractmethod
    def _item_id(self, item: T) -> str:
        """Return a stable unique identifier for deduplication."""
        ...
