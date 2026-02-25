"""News API stream client (HTTP polling)."""

from __future__ import annotations

import logging

import httpx

from streams.base import PollingStream
from streams.config import NewsConfig
from streams.news.models import NewsArticle
from streams.utils.rate_limiter import TokenBucketRateLimiter

logger = logging.getLogger(__name__)

# Free tier: 100 requests/day = ~1 request / 14.4 minutes
# Default poll_interval is 900s (15 min) to stay well within limits.
_DEFAULT_POLL_INTERVAL = 900.0


class NewsStream(PollingStream[NewsArticle]):
    """
    Streams news articles from the News API via polling.

    Free tier allows 100 requests/day, so the default poll interval
    is 15 minutes. Adjust `poll_interval` if you have a paid plan.

    Example::

        stream = NewsStream(queries=["artificial intelligence", "climate"])
        await stream.start()
        async for event in stream:
            print(event.payload.title)
    """

    source_name = "news"
    poll_interval = _DEFAULT_POLL_INTERVAL

    def __init__(
        self,
        queries: list[str] | None = None,
        language: str = "en",
        page_size: int = 20,
        config: NewsConfig | None = None,
    ) -> None:
        super().__init__()
        self._queries = queries or ["technology"]
        self._language = language
        self._page_size = page_size
        self._config = config or NewsConfig.from_env()
        # 100 requests/day ≈ 0.00116 req/s
        self._rate_limiter = TokenBucketRateLimiter(rate=0.001, capacity=5.0)

    async def _fetch_batch(self) -> list[NewsArticle]:
        articles: list[NewsArticle] = []
        async with httpx.AsyncClient() as client:
            for query in self._queries:
                await self._rate_limiter.acquire()
                try:
                    response = await client.get(
                        f"{self._config.base_url}/everything",
                        params={
                            "q": query,
                            "language": self._language,
                            "pageSize": self._page_size,
                            "sortBy": "publishedAt",
                            "apiKey": self._config.api_key,
                        },
                        timeout=30.0,
                    )
                    response.raise_for_status()
                    data = response.json()
                    for article_data in data.get("articles", []):
                        try:
                            articles.append(NewsArticle.from_api(article_data, query))
                        except Exception:
                            logger.debug("Failed to parse article", exc_info=True)
                except httpx.HTTPStatusError as e:
                    logger.warning("News API HTTP error: %s", e)
                except Exception:
                    logger.exception("News API request failed")
        return articles

    def _item_id(self, item: NewsArticle) -> str:
        return item.url
