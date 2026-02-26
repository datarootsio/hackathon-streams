"""HackerNews stream client (HTTP polling)."""

from __future__ import annotations

import asyncio
import logging

import httpx

from streams.base import PollingStream
from streams.config import HackerNewsConfig
from streams.hackernews.models import HNStory

logger = logging.getLogger(__name__)


class HackerNewsStream(PollingStream[HNStory]):
    """
    Streams new stories from HackerNews via polling.

    Polls /newstories.json every 30 seconds, then fetches item details
    concurrently for any stories not yet seen.

    Example::

        stream = HackerNewsStream()
        await stream.start()
        async for event in stream:
            print(event.payload.title)
    """

    source_name = "hackernews"
    poll_interval = 30.0

    def __init__(
        self,
        limit: int = 25,
        config: HackerNewsConfig | None = None,
    ) -> None:
        super().__init__()
        self._limit = limit
        self._config = config or HackerNewsConfig.from_env()

    async def _fetch_batch(self) -> list[HNStory]:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                # Step 1: get newest story IDs
                resp = await client.get(f"{self._config.base_url}/newstories.json")
                resp.raise_for_status()
                all_ids = resp.json()  # up to 500 ints, newest first

                # Only fetch IDs we haven't seen yet
                new_ids = [str(i) for i in all_ids if str(i) not in self._seen_set][: self._limit]
                if not new_ids:
                    return []

                # Step 2: fetch item details concurrently
                async def fetch_item(item_id: str) -> HNStory | None:
                    try:
                        r = await client.get(f"{self._config.base_url}/item/{item_id}.json")
                        r.raise_for_status()
                        data = r.json()
                        if not data or data.get("dead") or data.get("deleted"):
                            return None
                        if data.get("type") != "story":
                            return None
                        return HNStory.from_api(data)
                    except Exception:
                        logger.debug("Failed to fetch HN item %s", item_id, exc_info=True)
                        return None

                results = await asyncio.gather(*[fetch_item(i) for i in new_ids])
        except httpx.HTTPStatusError as e:
            logger.warning("HackerNews API HTTP error: %s", e)
            return []
        except Exception:
            logger.exception("HackerNews API request failed")
            return []
        return [s for s in results if s is not None]

    def _item_id(self, item: HNStory) -> str:
        return item.id
