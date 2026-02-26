"""
Multi-source stream example — all sources running simultaneously.

Wikipedia, Reddit, HackerNews, and Bluesky work out of the box (no credentials needed).
News API requires NEWS_API_KEY in .env.
GTFS defaults to MBTA Boston (also no credentials needed).

Run with:
    uv run python examples/multi_source_example.py
"""

import asyncio
import os

from dotenv import load_dotenv

from streams.base import StreamEvent
from streams.utils.logging import setup_logging
from streams.wikipedia import WikipediaStream, WikiEdit
from streams.reddit import RedditStream, RedditPost
from streams.news import NewsStream, NewsArticle
from streams.gtfs import GTFSStream, VehiclePosition, TripUpdate, ServiceAlert
from streams.moltbook import MoltbookStream, MoltbookPost
from streams.hackernews import HackerNewsStream, HNStory
from streams.bluesky import BlueskyStream, BSkyPost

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
            assert isinstance(payload, RedditPost)
            print(f"{ts} [REDDIT] r/{payload.subreddit}: {payload.title[:60]}")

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

        case "moltbook":
            assert isinstance(payload, MoltbookPost)
            print(f"{ts} [MOLTBOOK] m/{payload.submolt}: {payload.title[:60]}")

        case "hackernews":
            assert isinstance(payload, HNStory)
            print(f"{ts} [HN] {payload.title[:70]} (+{payload.score})")

        case "bluesky":
            assert isinstance(payload, BSkyPost)
            print(f"{ts} [BSKY] {payload.text[:70]}")


async def main() -> None:
    setup_logging()

    streams = []

    # Wikipedia — always on
    wiki = WikipediaStream()
    wiki.on_event(handle_event)
    streams.append(wiki)

    # Reddit — always on (uses public RSS feeds, no credentials needed)
    reddit = RedditStream(subreddits=["technology", "science"])
    reddit.on_event(handle_event)
    streams.append(reddit)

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

    # Moltbook — requires API key
    if os.getenv("MOLTBOOK_API_KEY"):
        moltbook = MoltbookStream()
        moltbook.on_event(handle_event)
        streams.append(moltbook)
    else:
        print("Skipping Moltbook (MOLTBOOK_API_KEY not set)")

    # HackerNews — no auth needed
    hn = HackerNewsStream()
    hn.on_event(handle_event)
    streams.append(hn)

    # Bluesky — no auth needed (high-volume real-time stream)
    bsky = BlueskyStream(languages=["en"])
    bsky.on_event(handle_event)
    streams.append(bsky)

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
