"""Wikipedia SSE stream client."""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

import httpx
from httpx_sse import aconnect_sse

from streams.base import BaseStream
from streams.config import WikipediaConfig
from streams.wikipedia.models import WikiEdit

logger = logging.getLogger(__name__)


class WikipediaStream(BaseStream[WikiEdit]):
    """
    Streams Wikipedia recent changes via Server-Sent Events.

    No authentication required. Yields `WikiEdit` objects.

    Example::

        stream = WikipediaStream()
        await stream.start()
        async for event in stream:
            print(event.payload.title, event.payload.delta)
    """

    source_name = "wikipedia"

    def __init__(self, config: WikipediaConfig | None = None) -> None:
        super().__init__()
        self._config = config or WikipediaConfig.from_env()

    async def _iter_events(self) -> AsyncGenerator[WikiEdit, None]:
        headers = {"User-Agent": self._config.user_agent}
        async with httpx.AsyncClient(timeout=None, headers=headers) as client:
            async with aconnect_sse(client, "GET", self._config.stream_url) as event_source:
                async for sse in event_source.aiter_sse():
                    if sse.event != "message" and sse.data == "":
                        continue
                    try:
                        data = json.loads(sse.data)
                    except json.JSONDecodeError:
                        continue

                    # Only process actual edits (type == "edit" or "new")
                    if data.get("type") not in ("edit", "new"):
                        continue

                    try:
                        yield WikiEdit.from_event(data)
                    except Exception:
                        logger.debug("Failed to parse WikiEdit", exc_info=True)
