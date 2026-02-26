"""Tests for Reddit models and stream (RSS-based, no PRAW)."""

from __future__ import annotations

import pytest
import respx
import httpx

from streams.reddit.models import RedditPost
from streams.reddit.client import RedditStream, _parse_rss

# ── Sample Atom XML ────────────────────────────────────────────────────────────

_ATOM_FEED = """\
<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>new posts from r/python</title>
  <entry>
    <id>t3_abc123</id>
    <title>How to use dataclasses in Python</title>
    <author><name>/u/testuser</name></author>
    <link href="https://www.reddit.com/r/python/comments/abc123/how_to_use_dataclasses/"/>
    <updated>2024-11-14T12:34:56+00:00</updated>
    <content type="html">&lt;p&gt;A great post about dataclasses&lt;/p&gt;</content>
  </entry>
  <entry>
    <id>t3_def456</id>
    <title>Another Python post</title>
    <author><name>/u/anotheruser</name></author>
    <link href="https://www.reddit.com/r/python/comments/def456/another_python_post/"/>
    <updated>2024-11-14T11:00:00+00:00</updated>
    <content type="html">&lt;p&gt;Another post&lt;/p&gt;</content>
  </entry>
</feed>
"""

_SINGLE_ENTRY_XML = """\
<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>t3_abc123</id>
    <title>How to use dataclasses in Python</title>
    <author><name>/u/testuser</name></author>
    <link href="https://www.reddit.com/r/python/comments/abc123/how_to_use_dataclasses/"/>
    <updated>2024-11-14T12:34:56+00:00</updated>
    <content type="html">&lt;p&gt;Body text here&lt;/p&gt;</content>
  </entry>
</feed>
"""


# ── Model tests ────────────────────────────────────────────────────────────────


def test_reddit_post_from_atom_entry():
    import xml.etree.ElementTree as ET

    _ATOM = "http://www.w3.org/2005/Atom"
    root = ET.fromstring(_SINGLE_ENTRY_XML)
    entry = root.find(f"{{{_ATOM}}}entry")
    post = RedditPost.from_atom_entry(entry, "python")

    assert post.id == "abc123"
    assert post.subreddit == "python"
    assert post.title == "How to use dataclasses in Python"
    assert post.author == "testuser"
    assert "reddit.com" in post.permalink
    assert post.description != ""


def test_reddit_post_frozen():
    import xml.etree.ElementTree as ET

    _ATOM = "http://www.w3.org/2005/Atom"
    root = ET.fromstring(_SINGLE_ENTRY_XML)
    entry = root.find(f"{{{_ATOM}}}entry")
    post = RedditPost.from_atom_entry(entry, "python")

    with pytest.raises(Exception):
        post.title = "changed"  # type: ignore


def test_reddit_post_author_strips_prefix():
    import xml.etree.ElementTree as ET

    _ATOM = "http://www.w3.org/2005/Atom"
    root = ET.fromstring(_SINGLE_ENTRY_XML)
    entry = root.find(f"{{{_ATOM}}}entry")
    post = RedditPost.from_atom_entry(entry, "python")

    # Author should NOT start with "/u/"
    assert not post.author.startswith("/u/")
    assert post.author == "testuser"


def test_reddit_post_id_strips_t3_prefix():
    import xml.etree.ElementTree as ET

    _ATOM = "http://www.w3.org/2005/Atom"
    root = ET.fromstring(_SINGLE_ENTRY_XML)
    entry = root.find(f"{{{_ATOM}}}entry")
    post = RedditPost.from_atom_entry(entry, "python")

    assert post.id == "abc123"
    assert not post.id.startswith("t3_")


# ── Parse RSS helper ───────────────────────────────────────────────────────────


def test_parse_rss_returns_posts():
    posts = _parse_rss(_ATOM_FEED, "python")
    assert len(posts) == 2
    assert all(isinstance(p, RedditPost) for p in posts)
    assert posts[0].id == "abc123"
    assert posts[1].id == "def456"


def test_parse_rss_invalid_xml():
    posts = _parse_rss("not valid xml", "python")
    assert posts == []


# ── Stream tests ───────────────────────────────────────────────────────────────


def test_reddit_stream_item_id():
    stream = RedditStream(subreddits=["python"])
    import xml.etree.ElementTree as ET

    _ATOM_NS = "http://www.w3.org/2005/Atom"
    root = ET.fromstring(_SINGLE_ENTRY_XML)
    entry = root.find(f"{{{_ATOM_NS}}}entry")
    post = RedditPost.from_atom_entry(entry, "python")
    assert stream._item_id(post) == "abc123"


@pytest.mark.asyncio
async def test_reddit_stream_fetch_batch():
    stream = RedditStream(subreddits=["python"])
    url = "https://www.reddit.com/r/python/new/.rss"

    with respx.mock(base_url="https://www.reddit.com") as mock:
        mock.get("/r/python/new/.rss", params={"limit": "25"}).mock(
            return_value=httpx.Response(200, text=_ATOM_FEED)
        )
        posts = await stream._fetch_batch()

    assert len(posts) == 2
    assert all(isinstance(p, RedditPost) for p in posts)
    assert posts[0].subreddit == "python"
