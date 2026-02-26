"""Configuration dataclasses loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass
class RedditConfig:
    user_agent: str = field(
        default_factory=lambda: os.getenv(
            "REDDIT_USER_AGENT", "hackathon-streams/1.0 (https://github.com/hackathon-streams)"
        )
    )

    @classmethod
    def from_env(cls) -> "RedditConfig":
        return cls()


@dataclass
class NewsConfig:
    api_key: str = field(default_factory=lambda: os.environ["NEWS_API_KEY"])
    base_url: str = "https://newsapi.org/v2"

    @classmethod
    def from_env(cls) -> "NewsConfig":
        return cls()


@dataclass
class MoltbookConfig:
    api_key: str = field(default_factory=lambda: os.environ["MOLTBOOK_API_KEY"])
    base_url: str = "https://www.moltbook.com/api/v1"

    @classmethod
    def from_env(cls) -> "MoltbookConfig":
        return cls()


@dataclass
class HackerNewsConfig:
    base_url: str = "https://hacker-news.firebaseio.com/v0"

    @classmethod
    def from_env(cls) -> "HackerNewsConfig":
        return cls()


@dataclass
class BlueskyConfig:
    base_url: str = "wss://jetstream2.us-east.bsky.network/subscribe"

    @classmethod
    def from_env(cls) -> "BlueskyConfig":
        return cls()


@dataclass
class GTFSConfig:
    feed_url: str = field(
        default_factory=lambda: os.getenv(
            "GTFS_FEED_URL",
            # MBTA (Boston) — free, no auth required; swap for your local agency
            "https://cdn.mbta.com/realtime/VehiclePositions.pb",
        )
    )
    api_key: str = field(default_factory=lambda: os.getenv("GTFS_API_KEY", ""))
    feed_id: str = field(default_factory=lambda: os.getenv("GTFS_FEED_ID", "mbta"))

    @classmethod
    def from_env(cls) -> "GTFSConfig":
        return cls()


@dataclass
class WikipediaConfig:
    """Wikipedia SSE stream requires no authentication."""

    stream_url: str = "https://stream.wikimedia.org/v2/stream/recentchange"
    user_agent: str = field(
        default_factory=lambda: os.getenv(
            "WIKIPEDIA_USER_AGENT", "hackathon-streams/1.0 (https://github.com/hackathon-streams)"
        )
    )

    @classmethod
    def from_env(cls) -> "WikipediaConfig":
        return cls()
