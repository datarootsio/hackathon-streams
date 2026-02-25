"""Reddit stream client using PRAW wrapped in asyncio.to_thread."""

from __future__ import annotations

import asyncio
import logging
from typing import AsyncGenerator, Union

import praw

from streams.base import BaseStream
from streams.config import RedditConfig
from streams.reddit.models import RedditPost, RedditComment

logger = logging.getLogger(__name__)

RedditItem = Union[RedditPost, RedditComment]


class RedditStream(BaseStream[RedditItem]):
    """
    Streams Reddit posts and comments via PRAW.

    PRAW's blocking stream is wrapped in `asyncio.to_thread` so it doesn't
    block the event loop. Yields `RedditPost` and `RedditComment` objects.

    Example::

        stream = RedditStream(subreddits=["python", "machinelearning"])
        await stream.start()
        async for event in stream:
            print(event.payload)
    """

    source_name = "reddit"

    def __init__(
        self,
        subreddits: list[str] | None = None,
        include_comments: bool = True,
        config: RedditConfig | None = None,
    ) -> None:
        super().__init__()
        self._subreddits = subreddits or ["all"]
        self._include_comments = include_comments
        self._config = config or RedditConfig.from_env()
        self._reddit = praw.Reddit(
            client_id=self._config.client_id,
            client_secret=self._config.client_secret,
            user_agent=self._config.user_agent,
        )

    async def _iter_events(self) -> AsyncGenerator[RedditItem, None]:
        subreddit = self._reddit.subreddit("+".join(self._subreddits))

        # Run submission stream and comment stream concurrently
        queue: asyncio.Queue[RedditItem] = asyncio.Queue()

        async def _pump_submissions() -> None:
            await asyncio.to_thread(_fill_submissions, subreddit, queue)

        async def _pump_comments() -> None:
            if self._include_comments:
                await asyncio.to_thread(_fill_comments, subreddit, queue)

        tasks = [
            asyncio.create_task(_pump_submissions()),
        ]
        if self._include_comments:
            tasks.append(asyncio.create_task(_pump_comments()))

        try:
            while True:
                item = await queue.get()
                yield item
        finally:
            for task in tasks:
                task.cancel()
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass


def _fill_submissions(subreddit, queue: asyncio.Queue) -> None:
    """Blocking PRAW submission stream — runs in a thread."""
    loop = asyncio.new_event_loop()
    try:
        for submission in subreddit.stream.submissions(skip_existing=True):
            try:
                post = RedditPost.from_submission(submission)
                loop.run_until_complete(queue.put(post))
            except Exception:
                logger.debug("Failed to parse submission", exc_info=True)
    finally:
        loop.close()


def _fill_comments(subreddit, queue: asyncio.Queue) -> None:
    """Blocking PRAW comment stream — runs in a thread."""
    loop = asyncio.new_event_loop()
    try:
        for comment in subreddit.stream.comments(skip_existing=True):
            try:
                parsed = RedditComment.from_comment(comment)
                loop.run_until_complete(queue.put(parsed))
            except Exception:
                logger.debug("Failed to parse comment", exc_info=True)
    finally:
        loop.close()
