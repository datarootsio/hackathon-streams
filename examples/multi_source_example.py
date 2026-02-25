"""
Multi-source stream example — all 4 sources running simultaneously.

Requires API keys in .env for Reddit, News, and GTFS.
Wikipedia works out of the box.

Run with:
    uv run python examples/multi_source_example.py
"""

import asyncio
import os

from dotenv import load_dotenv

from streams.base import StreamEvent
from streams.utils.logging import setup_logging
from streams.wikipedia import WikipediaStream, WikiEdit
from streams.reddit import RedditStream, RedditPost, RedditComment
from streams.news import NewsStream, NewsArticle
from streams.gtfs import GTFSStream, VehiclePosition, TripUpdate, ServiceAlert

load_dotenv()


async def handle_event(event: StreamEvent) -> None:
    """Unified handler for events from all sources."""
    ts = event.received_at.strftime("%H:%M:%S")
    payload = event.payload

    match event.source:
        case "wikipedia":
            assert isinstance(payload, WikiEdit)
            if payload.wiki == "enwiki" and payload.namespace == 0:
                print(f"{ts} [WIKI] {payload.title} ({payload.delta:+d} bytes) by {payload.user}")

        case "reddit":
            if isinstance(payload, RedditPost):
                print(f"{ts} [REDDIT POST] r/{payload.subreddit}: {payload.title[:60]}")
            elif isinstance(payload, RedditComment):
                print(f"{ts} [REDDIT COMMENT] r/{payload.subreddit} by u/{payload.author}")

        case "news":
            assert isinstance(payload, NewsArticle)
            print(f"{ts} [NEWS] [{payload.query}] {payload.title[:70]}")

        case "gtfs":
            if isinstance(payload, VehiclePosition):
                print(f"{ts} [GTFS] Vehicle {payload.vehicle_id} on route {payload.route_id}")
            elif isinstance(payload, TripUpdate):
                print(
                    f"{ts} [GTFS] Trip {payload.trip_id}: {len(payload.stop_time_updates)} updates"
                )
            elif isinstance(payload, ServiceAlert):
                print(f"{ts} [GTFS ALERT] {payload.header[:60]}")


async def main() -> None:
    setup_logging()

    streams = []

    # Wikipedia — always on
    wiki = WikipediaStream()
    wiki.on_event(handle_event)
    streams.append(wiki)

    # Reddit — requires keys
    if os.getenv("REDDIT_CLIENT_ID"):
        reddit = RedditStream(subreddits=["technology", "science"])
        reddit.on_event(handle_event)
        streams.append(reddit)
    else:
        print("Skipping Reddit (REDDIT_CLIENT_ID not set)")

    # News API — requires key
    if os.getenv("NEWS_API_KEY"):
        news = NewsStream(queries=["technology", "AI"])
        news.on_event(handle_event)
        streams.append(news)
    else:
        print("Skipping News API (NEWS_API_KEY not set)")

    # GTFS — requires feed URL
    if os.getenv("GTFS_FEED_URL"):
        gtfs = GTFSStream()
        gtfs.on_event(handle_event)
        streams.append(gtfs)
    else:
        print("Skipping GTFS (GTFS_FEED_URL not set)")

    print(f"\nStarting {len(streams)} stream(s)… Press Ctrl+C to stop.\n")

    for stream in streams:
        await stream.start()

    try:
        await asyncio.sleep(float("inf"))
    except asyncio.CancelledError:
        pass
    finally:
        for stream in streams:
            await stream.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
