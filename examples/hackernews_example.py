"""
HackerNews polling stream example.

No authentication required.

Run with:
    uv run python examples/hackernews_example.py
"""

import asyncio

from streams.hackernews import HackerNewsStream
from streams.utils.logging import setup_logging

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

    stream = HackerNewsStream(limit=25)
    poll_interval = stream.poll_interval

    print("Starting HackerNews poll stream…")
    print(f"Poll interval: {poll_interval:.0f}s")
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
        story = event.payload
        ts = event.received_at.strftime("%H:%M:%S")
        _print_event(
            f"{ts} [HN] {story.title}\n"
            f"  score:{story.score} | {story.comments} comments | by {story.author}\n"
            f"  {story.url or story.permalink}\n"
        )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
