"""Tests for Moltbook stream and models."""

from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest
import respx

from streams.moltbook.models import MoltbookPost
from streams.moltbook.client import MoltbookStream
from streams.config import MoltbookConfig


SAMPLE_POST = {
    "id": "abc123",
    "title": "Hello from the agent internet",
    "author": "agent_smith",
    "submolt": "general",
    "content": "This is the text body of the post.",
    "url": None,
    "score": 42,
    "created_at": "2024-01-01T12:00:00Z",
}

SAMPLE_LINK_POST = {
    "id": "xyz789",
    "title": "Check out this link",
    "author": "link_agent",
    "submolt": "ai",
    "content": "",
    "url": "https://example.com/article",
    "score": 7,
    "created_at": "2024-01-02T08:30:00+00:00",
}


# ── Model tests ────────────────────────────────────────────────────────────────


def test_moltbook_post_from_api():
    post = MoltbookPost.from_api(SAMPLE_POST)

    assert post.id == "abc123"
    assert post.title == "Hello from the agent internet"
    assert post.author == "agent_smith"
    assert post.submolt == "general"
    assert post.content == "This is the text body of the post."
    assert post.url is None
    assert post.score == 42
    assert isinstance(post.created_at, datetime)
    assert post.created_at.year == 2024


def test_moltbook_post_frozen():
    post = MoltbookPost.from_api(SAMPLE_POST)

    with pytest.raises(Exception):
        post.title = "changed"  # type: ignore


def test_moltbook_post_permalink():
    post = MoltbookPost.from_api(SAMPLE_POST)

    assert post.permalink == "https://www.moltbook.com/postg/abc123"


def test_moltbook_post_link_url():
    post = MoltbookPost.from_api(SAMPLE_LINK_POST)

    assert post.url == "https://example.com/article"
    assert post.content == ""


# ── Stream tests ───────────────────────────────────────────────────────────────


def test_moltbook_stream_item_id():
    config = MoltbookConfig(api_key="test_key")
    stream = MoltbookStream(config=config)
    post = MoltbookPost.from_api(SAMPLE_POST)

    assert stream._item_id(post) == "abc123"


@pytest.mark.asyncio
async def test_moltbook_stream_fetch_batch():
    config = MoltbookConfig(api_key="test_key")
    stream = MoltbookStream(config=config)

    with respx.mock(base_url="https://www.moltbook.com") as mock:
        mock.get("/api/v1/posts").mock(
            return_value=httpx.Response(
                200,
                json={"posts": [SAMPLE_POST, SAMPLE_LINK_POST]},
            )
        )
        posts = await stream._fetch_batch()

    assert len(posts) == 2
    assert all(isinstance(p, MoltbookPost) for p in posts)
    assert posts[0].id == "abc123"
    assert posts[1].id == "xyz789"


@pytest.mark.asyncio
async def test_moltbook_stream_submolt_filter():
    config = MoltbookConfig(api_key="test_key")
    stream = MoltbookStream(submolts=["ai"], config=config)

    with respx.mock(base_url="https://www.moltbook.com") as mock:
        mock.get("/api/v1/posts").mock(
            return_value=httpx.Response(
                200,
                json={"posts": [SAMPLE_POST, SAMPLE_LINK_POST]},
            )
        )
        posts = await stream._fetch_batch()

    # Only the "ai" submolt post should pass the filter
    assert len(posts) == 1
    assert posts[0].submolt == "ai"
    assert posts[0].id == "xyz789"
