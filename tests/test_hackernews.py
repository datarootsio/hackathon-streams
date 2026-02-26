"""Tests for HackerNews models and stream."""

from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest
import respx

from streams.hackernews.models import HNStory
from streams.hackernews.client import HackerNewsStream
from streams.config import HackerNewsConfig

# ── Sample data ────────────────────────────────────────────────────────────────

_STORY_DATA = {
    "id": 8863,
    "by": "dhouston",
    "title": "My YC app: Dropbox - Throw away your USB drive",
    "url": "http://www.getdropbox.com/u/2/screencast.html",
    "score": 111,
    "descendants": 71,
    "time": 1175714200,
    "type": "story",
}

_TEXT_POST_DATA = {
    "id": 12345,
    "by": "pg",
    "title": "Ask HN: What are you working on?",
    "text": "<p>Share what you&#x27;re working on.</p>",
    "score": 42,
    "descendants": 100,
    "time": 1175714200,
    "type": "story",
}

_BASE_URL = "https://hacker-news.firebaseio.com/v0"


# ── Model tests ────────────────────────────────────────────────────────────────


def test_hn_story_from_api():
    story = HNStory.from_api(_STORY_DATA)

    assert story.id == "8863"
    assert story.title == "My YC app: Dropbox - Throw away your USB drive"
    assert story.author == "dhouston"
    assert story.url == "http://www.getdropbox.com/u/2/screencast.html"
    assert story.text is None
    assert story.score == 111
    assert story.comments == 71
    assert isinstance(story.created_at, datetime)
    assert story.created_at.tzinfo == timezone.utc


def test_hn_story_frozen():
    story = HNStory.from_api(_STORY_DATA)

    with pytest.raises(Exception):
        story.title = "changed"  # type: ignore


def test_hn_story_permalink():
    story = HNStory.from_api(_STORY_DATA)

    assert story.permalink == "https://news.ycombinator.com/item?id=8863"


def test_hn_story_no_url():
    story = HNStory.from_api(_TEXT_POST_DATA)

    assert story.url is None
    assert story.text is not None
    assert "working on" in story.text


# ── Stream tests ───────────────────────────────────────────────────────────────


def test_hn_stream_item_id():
    stream = HackerNewsStream()
    story = HNStory.from_api(_STORY_DATA)
    assert stream._item_id(story) == "8863"


@pytest.mark.asyncio
async def test_hn_stream_fetch_batch():
    config = HackerNewsConfig(base_url=_BASE_URL)
    stream = HackerNewsStream(limit=1, config=config)

    with respx.mock(base_url=_BASE_URL) as mock:
        mock.get("/newstories.json").mock(
            return_value=httpx.Response(200, json=[8863])
        )
        mock.get("/item/8863.json").mock(
            return_value=httpx.Response(200, json=_STORY_DATA)
        )
        stories = await stream._fetch_batch()

    assert len(stories) == 1
    assert isinstance(stories[0], HNStory)
    assert stories[0].id == "8863"
    assert stories[0].author == "dhouston"


@pytest.mark.asyncio
async def test_hn_stream_skips_dead_stories():
    config = HackerNewsConfig(base_url=_BASE_URL)
    stream = HackerNewsStream(limit=2, config=config)

    dead_story = {**_STORY_DATA, "id": 9999, "dead": True}
    deleted_story = {**_STORY_DATA, "id": 10000, "deleted": True}

    with respx.mock(base_url=_BASE_URL) as mock:
        mock.get("/newstories.json").mock(
            return_value=httpx.Response(200, json=[9999, 10000])
        )
        mock.get("/item/9999.json").mock(
            return_value=httpx.Response(200, json=dead_story)
        )
        mock.get("/item/10000.json").mock(
            return_value=httpx.Response(200, json=deleted_story)
        )
        stories = await stream._fetch_batch()

    assert stories == []
