"""Data models for HackerNews stories."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class HNStory:
    """A story from the HackerNews API."""

    id: str
    title: str
    author: str       # "by" field
    url: str | None   # None for Ask HN / Show HN (text posts)
    text: str | None  # HTML body for text posts; None for link posts
    score: int
    comments: int     # "descendants" field
    created_at: datetime
    permalink: str    # https://news.ycombinator.com/item?id={id}

    @classmethod
    def from_api(cls, data: dict) -> "HNStory":
        """Parse a raw HackerNews API item dict."""
        story_id = str(data["id"])
        return cls(
            id=story_id,
            title=data.get("title", ""),
            author=data.get("by", ""),
            url=data.get("url") or None,
            text=data.get("text") or None,
            score=int(data.get("score", 0)),
            comments=int(data.get("descendants", 0)),
            created_at=datetime.fromtimestamp(data.get("time", 0), tz=timezone.utc),
            permalink=f"https://news.ycombinator.com/item?id={story_id}",
        )
