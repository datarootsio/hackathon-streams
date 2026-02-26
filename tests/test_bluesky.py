"""Tests for Bluesky models and stream."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest

from streams.bluesky.models import BSkyPost
from streams.bluesky.client import BlueskyStream
from streams.config import BlueskyConfig

# ── Sample data ────────────────────────────────────────────────────────────────

_DID = "did:plc:eygmaihciaxprqvxpfvl6flk"
_RKEY = "3l4rggx2yjq2s"

_EVENT_DATA = {
    "did": _DID,
    "time_us": 1725911162329308,
    "kind": "commit",
    "commit": {
        "operation": "create",
        "collection": "app.bsky.feed.post",
        "rkey": _RKEY,
        "record": {
            "$type": "app.bsky.feed.post",
            "text": "Hello world!",
            "createdAt": "2024-09-09T19:46:02.102Z",
            "langs": ["en"],
        },
    },
}


# ── WebSocket mock helpers ─────────────────────────────────────────────────────


class _MockWebSocket:
    """Async-iterable mock that yields a fixed list of messages then stops."""

    def __init__(self, messages: list[str]) -> None:
        self._iter = iter(messages)

    def __aiter__(self):
        return self

    async def __anext__(self) -> str:
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration


class _MockWSContext:
    """Async context manager that returns a _MockWebSocket."""

    def __init__(self, messages: list[str]) -> None:
        self._ws = _MockWebSocket(messages)

    async def __aenter__(self):
        return self._ws

    async def __aexit__(self, *args):
        return False


def _ws_mock(messages: list[str]):
    return _MockWSContext(messages)


# ── Model tests ────────────────────────────────────────────────────────────────


def test_bsky_post_from_event():
    post = BSkyPost.from_event(_EVENT_DATA)

    assert post.author_did == _DID
    assert post.text == "Hello world!"
    assert post.langs == ["en"]
    assert isinstance(post.created_at, datetime)
    assert post.created_at.tzinfo == timezone.utc


def test_bsky_post_frozen():
    post = BSkyPost.from_event(_EVENT_DATA)

    with pytest.raises(Exception):
        post.text = "changed"  # type: ignore


def test_bsky_post_permalink():
    post = BSkyPost.from_event(_EVENT_DATA)

    assert post.permalink == f"https://bsky.app/profile/{_DID}/post/{_RKEY}"


def test_bsky_post_uri():
    post = BSkyPost.from_event(_EVENT_DATA)

    assert post.uri == f"at://{_DID}/app.bsky.feed.post/{_RKEY}"


def test_bsky_post_invalid_date():
    bad_event = {
        **_EVENT_DATA,
        "commit": {
            **_EVENT_DATA["commit"],
            "record": {**_EVENT_DATA["commit"]["record"], "createdAt": "not-a-date"},
        },
    }
    post = BSkyPost.from_event(bad_event)

    # Should fall back to a recent time without raising
    assert isinstance(post.created_at, datetime)
    assert post.created_at.tzinfo == timezone.utc


# ── Stream tests ───────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_bsky_stream_filters_non_posts():
    config = BlueskyConfig()
    stream = BlueskyStream(config=config)

    identity_event = json.dumps({"kind": "identity", "did": _DID})
    delete_event = json.dumps({
        "did": _DID,
        "kind": "commit",
        "commit": {"operation": "delete", "collection": "app.bsky.feed.post", "rkey": _RKEY},
    })

    with patch("streams.bluesky.client.websockets.connect", return_value=_ws_mock([identity_event, delete_event])):
        results = [p async for p in stream._iter_events()]

    assert results == []


@pytest.mark.asyncio
async def test_bsky_stream_language_filter():
    config = BlueskyConfig()
    stream = BlueskyStream(languages=["en"], config=config)

    en_event = json.dumps(_EVENT_DATA)
    pt_event = json.dumps({
        **_EVENT_DATA,
        "commit": {
            **_EVENT_DATA["commit"],
            "record": {**_EVENT_DATA["commit"]["record"], "langs": ["pt"]},
        },
    })

    with patch("streams.bluesky.client.websockets.connect", return_value=_ws_mock([en_event, pt_event])):
        results = [p async for p in stream._iter_events()]

    assert len(results) == 1
    assert results[0].langs == ["en"]
