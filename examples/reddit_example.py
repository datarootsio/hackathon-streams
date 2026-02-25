"""
Reddit near-real-time post and comment stream example.

Requires REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET in .env

Run with:
    uv run python examples/reddit_example.py
"""

import asyncio

from dotenv import load_dotenv

from streams.reddit import RedditStream, RedditPost, RedditComment
from streams.utils.logging import setup_logging


load_dotenv()


async def main() -> None:
    setup_logging()

    # Stream posts and comments from a few subreddits
    stream = RedditStream(
        subreddits=["technology", "science", "python"],
        include_comments=True,
    )

    print("Connecting to Reddit stream…")
    print("Press Ctrl+C to stop.\n")

    await stream.start()

    async for event in stream:
        item = event.payload
        ts = event.received_at.strftime("%H:%M:%S")

        if isinstance(item, RedditPost):
            print(f"{ts} [POST] r/{item.subreddit}")
            print(f"  {item.title}")
            print(f"  {item.permalink}")
        elif isinstance(item, RedditComment):
            print(f"{ts} [COMMENT] r/{item.subreddit} by u/{item.author}")
            print(f"  {item.body[:120].strip()}")
        print()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
