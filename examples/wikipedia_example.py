"""
Wikipedia live edit stream example — no configuration needed!

Run with:
    uv run python examples/wikipedia_example.py
"""

import asyncio

from streams.utils.logging import setup_logging
from streams.wikipedia import WikipediaStream


async def main() -> None:
    setup_logging()

    stream = WikipediaStream()

    print("Connecting to Wikipedia edit stream…")
    print("Press Ctrl+C to stop.\n")

    await stream.start()

    async for event in stream:
        edit = event.payload
        # Only show main article namespace on English Wikipedia
        if edit.wiki != "enwiki" or edit.namespace != 0:
            continue

        bot_tag = " [bot]" if edit.is_bot else ""
        new_tag = " [NEW PAGE]" if edit.is_new_page else ""
        minor_tag = " [minor]" if edit.is_minor else ""
        delta_str = f"{edit.delta:+d} bytes"

        print(
            f"{event.received_at.strftime('%H:%M:%S')} | "
            f"{edit.title:<50} | "
            f"{delta_str:>12} | "
            f"{edit.user}{bot_tag}{new_tag}{minor_tag} | "
            f"{edit.page_url}"
        )

        if edit.comment:
            print(f"  ↳ {edit.comment[:100]}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
