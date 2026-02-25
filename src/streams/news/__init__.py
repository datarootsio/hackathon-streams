"""News API stream via HTTP polling."""

from streams.news.client import NewsStream
from streams.news.models import NewsArticle

__all__ = ["NewsStream", "NewsArticle"]
