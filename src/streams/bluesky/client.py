"""Bluesky Jetstream client (WebSocket push stream)."""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

import websockets

from streams.base import BaseStream
from streams.config import BlueskyConfig
from streams.bluesky.models import BSkyPost

logger = logging.getLogger(__name__)


class BlueskyStream(BaseStream[BSkyPost]):
    """
    Streams new posts from Bluesky via the public Jetstream WebSocket feed.

    No authentication required. Connects to the Jetstream endpoint and
    filters for post creation events only.

    Example::

        stream = BlueskyStream(languages=["en"])
        await stream.start()
        async for event in stream:
            print(event.payload.text)
    """

    source_name = "bluesky"

    def __init__(
        self,
        languages: list[str] | None = None,
        config: BlueskyConfig | None = None,
    ) -> None:
        super().__init__()
        self._languages = languages  # optional client-side filter, e.g. ["en"]
        self._config = config or BlueskyConfig.from_env()

    async def _iter_events(self) -> AsyncGenerator[BSkyPost, None]:
        url = f"{self._config.base_url}?wantedCollections=app.bsky.feed.post"
        async with websockets.connect(url) as ws:
            async for message in ws:
                try:
                    data = json.loads(message)
                except json.JSONDecodeError:
                    continue
                if data.get("kind") != "commit":
                    continue
                commit = data.get("commit", {})
                if commit.get("operation") != "create":
                    continue
                try:
                    post = BSkyPost.from_event(data)
                except Exception:
                    logger.debug("Failed to parse BSky post", exc_info=True)
                    continue
                if self._languages and not any(lang in post.langs for lang in self._languages):
                    continue
                yield post
