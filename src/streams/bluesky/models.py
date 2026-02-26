"""Data models for Bluesky posts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class BSkyPost:
    """A post from the Bluesky Jetstream."""

    uri: str           # at://{did}/app.bsky.feed.post/{rkey}
    author_did: str    # did:plc:...
    text: str
    langs: list[str]   # language codes, e.g. ["en"]
    created_at: datetime
    permalink: str     # https://bsky.app/profile/{did}/post/{rkey}

    @classmethod
    def from_event(cls, data: dict) -> "BSkyPost":
        """Parse a raw Jetstream commit event dict."""
        did = data["did"]
        commit = data["commit"]
        rkey = commit["rkey"]
        record = commit["record"]
        try:
            created_at = datetime.fromisoformat(
                record.get("createdAt", "").replace("Z", "+00:00")
            )
        except (ValueError, AttributeError):
            created_at = datetime.now(tz=timezone.utc)
        return cls(
            uri=f"at://{did}/app.bsky.feed.post/{rkey}",
            author_did=did,
            text=record.get("text", ""),
            langs=record.get("langs") or [],
            created_at=created_at,
            permalink=f"https://bsky.app/profile/{did}/post/{rkey}",
        )
