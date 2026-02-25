"""Data models for Wikipedia recent-change events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class WikiEdit:
    """A single Wikipedia page edit from the SSE recent-change stream."""

    id: int
    wiki: str
    title: str
    namespace: int
    user: str
    is_bot: bool
    is_new_page: bool
    is_minor: bool
    comment: str
    old_length: int
    new_length: int
    delta: int
    revision_url: str
    timestamp: datetime
    server_name: str
    page_url: str

    @classmethod
    def from_event(cls, data: dict) -> "WikiEdit":
        """Parse a raw SSE event dict into a WikiEdit."""
        length = data.get("length") or {}
        revision = data.get("revision") or {}
        return cls(
            id=revision.get("new", 0),
            wiki=data.get("wiki", ""),
            title=data.get("title", ""),
            namespace=data.get("namespace", 0),
            user=data.get("user", ""),
            is_bot=data.get("bot", False),
            is_new_page=data.get("type") == "new",
            is_minor=data.get("minor", False),
            comment=data.get("comment", ""),
            old_length=length.get("old", 0) or 0,
            new_length=length.get("new", 0) or 0,
            delta=(length.get("new") or 0) - (length.get("old") or 0),
            revision_url=(
                f"https://{data.get('server_name', '')}/wiki/Special:Diff/{revision.get('new', '')}"
            ),
            timestamp=datetime.fromtimestamp(data.get("timestamp", 0), tz=timezone.utc),
            server_name=data.get("server_name", ""),
            page_url=data.get("meta", {}).get("uri", ""),
        )
