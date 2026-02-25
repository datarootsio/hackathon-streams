"""
News API polling stream example.

Requires NEWS_API_KEY in .env

Run with:
    uv run python examples/news_example.py

Rate limit note: the free tier allows 100 requests/day. With 2 queries
this example polls every 5 minutes; the built-in token-bucket limiter
will slow further polls automatically once the burst allowance is used.
"""

import asyncio

from dotenv import load_dotenv

from streams.news import NewsStream
from streams.utils.logging import setup_logging


load_dotenv()

_COUNTDOWN_ACTIVE = False


def _print_event(line: str) -> None:
    global _COUNTDOWN_ACTIVE
    if _COUNTDOWN_ACTIVE:
        print()  # end the in-place countdown line
        _COUNTDOWN_ACTIVE = False
    print(line)


async def main() -> None:
    global _COUNTDOWN_ACTIVE
    setup_logging()

    # Use 2 queries to stay well within the 100 req/day free tier.
    # poll_interval is overridden to 300s (5 min) for demo purposes;
    # the default in NewsStream is 900s for production use.
    stream = NewsStream(
        queries=["artificial intelligence", "climate change"],
        language="en",
    )
    stream.poll_interval = 300.0
    poll_interval = stream.poll_interval

    print("Starting News API poll stream…")
    print(f"Queries: {stream._queries}")
    print(f"Poll interval: {poll_interval:.0f}s (rate limiter may extend this)")
    print("Press Ctrl+C to stop.\n")

    await stream.start()

    last_event_time = asyncio.get_event_loop().time()

    while True:
        try:
            event = await asyncio.wait_for(stream.__anext__(), timeout=1.0)
        except asyncio.TimeoutError:
            elapsed = asyncio.get_event_loop().time() - last_event_time
            remaining = max(0.0, poll_interval - elapsed)
            print(
                f"\r  [waiting] next poll in {remaining:.0f}s ...   ",
                end="",
                flush=True,
            )
            _COUNTDOWN_ACTIVE = True
            continue
        except StopAsyncIteration:
            break

        last_event_time = asyncio.get_event_loop().time()
        article = event.payload
        ts = event.received_at.strftime("%H:%M:%S")
        _print_event(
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
