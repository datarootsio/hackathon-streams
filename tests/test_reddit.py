"""Tests for Reddit models (PRAW objects are mocked)."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from streams.reddit.models import RedditPost, RedditComment


def _make_submission(**kwargs):
    sub = MagicMock()
    sub.id = kwargs.get("id", "abc123")
    sub.subreddit = MagicMock(__str__=lambda self: kwargs.get("subreddit", "python"))
    sub.title = kwargs.get("title", "Test Post")
    sub.author = MagicMock(__str__=lambda self: kwargs.get("author", "test_user"))
    sub.url = kwargs.get("url", "https://example.com")
    sub.selftext = kwargs.get("selftext", "")
    sub.score = kwargs.get("score", 42)
    sub.num_comments = kwargs.get("num_comments", 5)
    sub.created_utc = kwargs.get("created_utc", 1700000000.0)
    sub.is_self = kwargs.get("is_self", False)
    sub.link_flair_text = kwargs.get("link_flair_text", None)
    sub.permalink = kwargs.get("permalink", "/r/python/comments/abc123/test_post/")
    return sub


def _make_comment(**kwargs):
    c = MagicMock()
    c.id = kwargs.get("id", "cmt456")
    c.subreddit = MagicMock(__str__=lambda self: kwargs.get("subreddit", "python"))
    c.author = MagicMock(__str__=lambda self: kwargs.get("author", "commenter"))
    c.body = kwargs.get("body", "Great post!")
    c.score = kwargs.get("score", 10)
    c.created_utc = kwargs.get("created_utc", 1700000100.0)
    c.link_id = kwargs.get("link_id", "t3_abc123")
    c.depth = kwargs.get("depth", 0)
    c.permalink = kwargs.get("permalink", "/r/python/comments/abc123/test_post/cmt456/")
    return c


def test_reddit_post_from_submission():
    sub = _make_submission()
    post = RedditPost.from_submission(sub)

    assert post.id == "abc123"
    assert post.subreddit == "python"
    assert post.title == "Test Post"
    assert post.author == "test_user"
    assert post.score == 42
    assert post.num_comments == 5
    assert isinstance(post.created_utc, datetime)
    assert post.is_self is False
    assert "reddit.com" in post.permalink


def test_reddit_post_deleted_author():
    sub = _make_submission()
    sub.author = None
    post = RedditPost.from_submission(sub)
    assert post.author == "[deleted]"


def test_reddit_post_frozen():
    sub = _make_submission()
    post = RedditPost.from_submission(sub)
    with pytest.raises(Exception):
        post.title = "changed"  # type: ignore


def test_reddit_comment_from_comment():
    c = _make_comment()
    comment = RedditComment.from_comment(c)

    assert comment.id == "cmt456"
    assert comment.subreddit == "python"
    assert comment.author == "commenter"
    assert comment.body == "Great post!"
    assert comment.score == 10
    assert comment.post_id == "abc123"
    assert comment.depth == 0
    assert "reddit.com" in comment.permalink


def test_reddit_comment_deleted_author():
    c = _make_comment()
    c.author = None
    comment = RedditComment.from_comment(c)
    assert comment.author == "[deleted]"


def test_reddit_comment_post_id_strips_prefix():
    c = _make_comment(link_id="t3_xyz789")
    comment = RedditComment.from_comment(c)
    assert comment.post_id == "xyz789"
