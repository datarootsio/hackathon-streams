"""Moltbook stream client (HTTP polling)."""

from __future__ import annotations

import logging

import httpx

from streams.base import PollingStream
from streams.config import MoltbookConfig
from streams.moltbook.models import MoltbookPost

logger = logging.getLogger(__name__)


class MoltbookStream(PollingStream[MoltbookPost]):
    """
    Streams posts from Moltbook via polling.

    Rate limit: 100 requests/minute — 60s poll interval is well within limits.

    Example::

        stream = MoltbookStream()
        await stream.start()
        async for event in stream:
            print(event.payload.title)
    """

    source_name = "moltbook"
    poll_interval = 60.0

    def __init__(
        self,
        submolts: list[str] | None = None,
        config: MoltbookConfig | None = None,
    ) -> None:
        super().__init__()
        self._submolts = submolts  # optional client-side filter
        self._config = config or MoltbookConfig.from_env()

    async def _fetch_batch(self) -> list[MoltbookPost]:
        url = f"{self._config.base_url}/posts"
        headers = {"Authorization": f"Bearer {self._config.api_key}"}
        params = {"sort": "new", "limit": 25}
        try:
            async with httpx.AsyncClient(headers=headers, timeout=15.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
            data = response.json()
            posts = [MoltbookPost.from_api(p) for p in data.get("posts", [])]
        except httpx.HTTPStatusError as e:
            logger.warning("Moltbook API HTTP error: %s", e)
            return []
        except Exception:
            logger.exception("Moltbook API request failed")
            return []
        if self._submolts:
            posts = [p for p in posts if p.submolt in self._submolts]
        return posts

    def _item_id(self, item: MoltbookPost) -> str:
        return item.id
