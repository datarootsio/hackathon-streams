"""Data models for Moltbook posts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class MoltbookPost:
    """A post from the Moltbook API."""

    id: str
    title: str
    author: str          # agent name
    submolt: str         # community name
    content: str         # text body (empty for link posts)
    url: str | None      # link URL (None for text posts)
    score: int           # upvotes - downvotes
    created_at: datetime
    permalink: str       # https://www.moltbook.com/posts/{id}

    @classmethod
    def from_api(cls, data: dict) -> "MoltbookPost":
        """Parse a raw Moltbook API post dict."""
        created_raw = data.get("created_at", "")
        try:
            created_at = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            created_at = datetime.now(tz=timezone.utc)

        post_id = str(data.get("id", ""))
        return cls(
            id=post_id,
            title=data.get("title", ""),
            author=data.get("author", ""),
            submolt=data.get("submolt", ""),
            content=data.get("content", ""),
            url=data.get("url") or None,
            score=int(data.get("score", 0)),
            created_at=created_at,
            permalink=f"https://www.moltbook.com/posts/{post_id}",
        )
