"""Tests for News API stream and models."""

import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from streams.news.models import NewsArticle
from streams.news.client import NewsStream


SAMPLE_ARTICLE = {
    "source": {"id": "techcrunch", "name": "TechCrunch"},
    "author": "Jane Doe",
    "title": "AI Breakthrough Announced",
    "description": "Researchers announce major AI breakthrough.",
    "url": "https://techcrunch.com/2024/01/01/ai-breakthrough",
    "urlToImage": "https://techcrunch.com/image.jpg",
    "publishedAt": "2024-01-01T12:00:00Z",
    "content": "Full article content here...",
}


def test_news_article_from_api():
    article = NewsArticle.from_api(SAMPLE_ARTICLE, query="AI")

    assert article.source_id == "techcrunch"
    assert article.source_name == "TechCrunch"
    assert article.author == "Jane Doe"
    assert article.title == "AI Breakthrough Announced"
    assert article.url == "https://techcrunch.com/2024/01/01/ai-breakthrough"
    assert isinstance(article.published_at, datetime)
    assert article.query == "AI"


def test_news_article_missing_source():
    data = dict(SAMPLE_ARTICLE, source=None)
    article = NewsArticle.from_api(data, query="test")
    assert article.source_id is None
    assert article.source_name == ""


def test_news_article_invalid_date():
    data = dict(SAMPLE_ARTICLE, publishedAt="not-a-date")
    article = NewsArticle.from_api(data, query="test")
    assert isinstance(article.published_at, datetime)


def test_news_article_frozen():
    article = NewsArticle.from_api(SAMPLE_ARTICLE, query="test")
    with pytest.raises(Exception):
        article.title = "changed"  # type: ignore


def test_news_article_item_id_is_url():
    article = NewsArticle.from_api(SAMPLE_ARTICLE, query="test")
    stream = NewsStream.__new__(NewsStream)
    assert stream._item_id(article) == article.url


@pytest.mark.asyncio
async def test_news_stream_fetch_batch():
    """Test that _fetch_batch parses API response correctly."""
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "articles": [SAMPLE_ARTICLE],
        "status": "ok",
        "totalResults": 1,
    }

    # Patch httpx.AsyncClient.get
    with patch("streams.news.client.httpx.AsyncClient") as MockClient:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        MockClient.return_value = mock_client

        # Also patch the rate limiter
        from streams.news import client as news_client
        from streams.config import NewsConfig
        stream = NewsStream.__new__(NewsStream)
        stream._queries = ["AI"]
        stream._language = "en"
        stream._page_size = 10
        stream._config = NewsConfig(api_key="test_key")
        stream._seen = __import__("collections").deque()
        stream._seen_set = set()

        from streams.utils.rate_limiter import TokenBucketRateLimiter
        stream._rate_limiter = TokenBucketRateLimiter(rate=1000.0)

        batch = await stream._fetch_batch()

    assert len(batch) == 1
    assert batch[0].title == "AI Breakthrough Announced"
