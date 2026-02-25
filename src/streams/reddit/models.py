"""Data models for Reddit posts (parsed from Atom RSS feed)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone

_ATOM = "http://www.w3.org/2005/Atom"


@dataclass(frozen=True)
class RedditPost:
    """A Reddit submission parsed from the public Atom RSS feed."""

    id: str
    subreddit: str
    title: str
    author: str
    permalink: str
    description: str
    created_utc: datetime

    @classmethod
    def from_atom_entry(cls, entry: ET.Element, subreddit: str) -> "RedditPost":
        """Parse a single <entry> element from Reddit's Atom feed."""

        def _text(tag: str) -> str:
            el = entry.find(f"{{{_ATOM}}}{tag}")
            return el.text or "" if el is not None else ""

        # Post ID: <id>t3_abc123</id>  →  strip "t3_"
        raw_id = _text("id")
        post_id = raw_id.replace("t3_", "", 1) if raw_id.startswith("t3_") else raw_id

        # Canonical URL from <link href="..."/>
        link_el = entry.find(f"{{{_ATOM}}}link")
        permalink = link_el.get("href", "") if link_el is not None else ""

        # Author: <author><name>/u/username</name></author>  →  strip "/u/"
        author_el = entry.find(f"{{{_ATOM}}}author/{{{_ATOM}}}name")
        raw_author = author_el.text or "" if author_el is not None else ""
        author = raw_author.lstrip("/u/") if raw_author.startswith("/u/") else raw_author

        # Published time
        updated = _text("updated")
        if updated:
            created_utc = datetime.fromisoformat(updated.replace("Z", "+00:00"))
        else:
            created_utc = datetime.now(timezone.utc)

        return cls(
            id=post_id,
            subreddit=subreddit,
            title=_text("title"),
            author=author,
            permalink=permalink,
            description=_text("content"),
            created_utc=created_utc,
        )
