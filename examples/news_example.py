"""
News API polling stream example.

Requires NEWS_API_KEY in .env

Run with:
    uv run python examples/news_example.py
"""

import asyncio

from dotenv import load_dotenv

from streams.news import NewsStream
from streams.utils.logging import setup_logging


load_dotenv()


async def main() -> None:
    setup_logging()

    stream = NewsStream(
        queries=["artificial intelligence", "climate change", "technology"],
        language="en",
    )

    print("Starting News API poll stream…")
    print("(First batch arrives immediately; subsequent batches every 15 minutes)")
    print("Press Ctrl+C to stop.\n")

    await stream.start()

    async for event in stream:
        article = event.payload
        ts = event.received_at.strftime("%H:%M:%S")
        print(
            f"{ts} [{article.query}] {article.source_name}\n"
            f"  {article.title}\n"
            f"  Published: {article.published_at.strftime('%Y-%m-%d %H:%M')}\n"
            f"  {article.url}\n"
        )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
