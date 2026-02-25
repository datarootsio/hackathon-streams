"""Data models for News API articles."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class NewsArticle:
    """A news article from the News API."""

    source_id: str | None
    source_name: str
    author: str | None
    title: str
    description: str | None
    url: str
    url_to_image: str | None
    published_at: datetime
    content: str | None
    query: str

    @classmethod
    def from_api(cls, data: dict, query: str) -> "NewsArticle":
        """Parse a raw News API article dict."""
        source = data.get("source") or {}
        published_raw = data.get("publishedAt", "")
        try:
            published_at = datetime.fromisoformat(published_raw.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            published_at = datetime.now(tz=timezone.utc)

        return cls(
            source_id=source.get("id"),
            source_name=source.get("name", ""),
            author=data.get("author"),
            title=data.get("title", ""),
            description=data.get("description"),
            url=data.get("url", ""),
            url_to_image=data.get("urlToImage"),
            published_at=published_at,
            content=data.get("content"),
            query=query,
        )
