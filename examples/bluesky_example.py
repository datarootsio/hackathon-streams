"""
Bluesky Jetstream real-time post stream example.

No authentication required.

Run with:
    uv run python examples/bluesky_example.py

Note: Bluesky is a high-volume stream. Expect many events per second.
"""

import asyncio

from streams.bluesky import BlueskyStream
from streams.utils.logging import setup_logging


async def main() -> None:
    setup_logging()

    stream = BlueskyStream(languages=["en"])

    print("Starting Bluesky Jetstream…")
    print("Filter: English posts only")
    print("Press Ctrl+C to stop.\n")

    await stream.start()

    async for event in stream:
        post = event.payload
        ts = event.received_at.strftime("%H:%M:%S")
        text_preview = post.text[:100].replace("\n", " ")
        print(
            f"{ts} [BSKY] {text_preview}\n"
            f"  {post.author_did[:40]}…\n"
            f"  {post.permalink}\n"
        )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
