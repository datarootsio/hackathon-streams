"""Tests for BaseStream and PollingStream."""

import asyncio
from datetime import datetime, timezone
from typing import AsyncGenerator

import pytest

from streams.base import BaseStream, PollingStream, StreamEvent, StreamError


class _CounterStream(BaseStream[int]):
    """Emits integers 0..n-1 then stops."""

    source_name = "counter"

    def __init__(self, count: int = 5) -> None:
        super().__init__()
        self._count = count

    async def _iter_events(self) -> AsyncGenerator[int, None]:
        for i in range(self._count):
            yield i


class _ErrorStream(BaseStream[int]):
    """Raises on first call, then yields once."""

    source_name = "error"

    def __init__(self) -> None:
        super().__init__()
        self._first = True

    async def _iter_events(self) -> AsyncGenerator[int, None]:
        if self._first:
            self._first = False
            raise RuntimeError("simulated error")
        yield 42
        self._running = False  # stop after one event


class _BatchStream(PollingStream[str]):
    source_name = "batch"
    poll_interval = 0.01

    def __init__(self, items: list[str]) -> None:
        super().__init__()
        self._items = items
        self._fetched = False

    async def _fetch_batch(self) -> list[str]:
        if self._fetched:
            return []
        self._fetched = True
        return self._items

    def _item_id(self, item: str) -> str:
        return item


# ----- BaseStream tests -----

@pytest.mark.asyncio
async def test_stream_event_fields():
    stream = _CounterStream(count=1)
    await stream.start()
    event = await asyncio.wait_for(stream.__anext__(), timeout=2)
    await stream.stop()

    assert isinstance(event, StreamEvent)
    assert event.source == "counter"
    assert isinstance(event.received_at, datetime)
    assert event.received_at.tzinfo == timezone.utc
    assert event.payload == 0


@pytest.mark.asyncio
async def test_stream_yields_all_items():
    stream = _CounterStream(count=5)
    await stream.start()
    items = []
    for _ in range(5):
        event = await asyncio.wait_for(stream.__anext__(), timeout=2)
        items.append(event.payload)
    await stream.stop()
    assert items == [0, 1, 2, 3, 4]


@pytest.mark.asyncio
async def test_callback_receives_events():
    received = []

    async def cb(event: StreamEvent) -> None:
        received.append(event.payload)

    stream = _CounterStream(count=3)
    stream.on_event(cb)
    await stream.start()
    # Wait for all events to be processed
    await asyncio.sleep(0.1)
    await stream.stop()
    assert received == [0, 1, 2]


@pytest.mark.asyncio
async def test_stream_start_idempotent():
    stream = _CounterStream(count=2)
    await stream.start()
    await stream.start()  # second call is a no-op
    assert stream._task is not None
    await stream.stop()


@pytest.mark.asyncio
async def test_stream_stop_cancels_task():
    stream = _CounterStream(count=1000)
    await stream.start()
    task = stream._task
    await stream.stop()
    assert stream._task is None
    assert task.done()


@pytest.mark.asyncio
async def test_stream_reconnects_after_error():
    stream = _ErrorStream()
    await stream.start()
    # Should get 42 after the error triggers backoff and retry
    event = await asyncio.wait_for(stream.__anext__(), timeout=5)
    await stream.stop()
    assert event.payload == 42


# ----- PollingStream tests -----

@pytest.mark.asyncio
async def test_polling_stream_yields_items():
    stream = _BatchStream(["a", "b", "c"])
    await stream.start()
    results = []
    for _ in range(3):
        event = await asyncio.wait_for(stream.__anext__(), timeout=2)
        results.append(event.payload)
    await stream.stop()
    assert set(results) == {"a", "b", "c"}


@pytest.mark.asyncio
async def test_polling_stream_deduplicates():
    stream = _BatchStream(["x", "y", "x"])  # "x" appears twice
    await stream.start()
    results = []
    # We should only get 2 unique items
    for _ in range(2):
        event = await asyncio.wait_for(stream.__anext__(), timeout=2)
        results.append(event.payload)
    await stream.stop()
    assert sorted(results) == ["x", "y"]


@pytest.mark.asyncio
async def test_polling_stream_source_name():
    stream = _BatchStream(["item"])
    await stream.start()
    event = await asyncio.wait_for(stream.__anext__(), timeout=2)
    await stream.stop()
    assert event.source == "batch"
