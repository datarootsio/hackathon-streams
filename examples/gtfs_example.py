"""
GTFS-Realtime stream example — vehicle positions, trip updates, service alerts.

Configure GTFS_FEED_URL (and optionally GTFS_MTA_API_KEY) in .env.

Run with:
    uv run python examples/gtfs_example.py
"""

import asyncio
import sys

from dotenv import load_dotenv

from streams.gtfs import GTFSStream, ServiceAlert, TripUpdate, VehiclePosition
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

    stream = GTFSStream()
    stream.poll_interval = 10.0
    poll_interval = stream.poll_interval

    print(f"Polling GTFS feed: {stream._config.feed_url}")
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
        entity = event.payload
        ts = event.received_at.strftime("%H:%M:%S")

        if isinstance(entity, VehiclePosition):
            pos_str = ""
            if entity.position:
                pos_str = f" @ ({entity.position.latitude:.4f}, {entity.position.longitude:.4f})"
            _print_event(
                f"{ts} [VEHICLE] {entity.vehicle_id}"
                f" route={entity.route_id}"
                f" status={entity.current_status}"
                f"{pos_str}"
            )

        elif isinstance(entity, TripUpdate):
            delays = [
                f"{u.stop_id}:{u.arrival_delay:+d}s"
                for u in entity.stop_time_updates[:3]
                if u.arrival_delay is not None
            ]
            _print_event(
                f"{ts} [TRIP] {entity.trip_id}"
                f" route={entity.route_id}"
                f" stops={len(entity.stop_time_updates)}"
                + (f" delays={delays}" if delays else "")
            )

        elif isinstance(entity, ServiceAlert):
            _print_event(
                f"{ts} [ALERT] {entity.alert_id}"
                f" [{entity.effect}] {entity.header[:80]}"
            )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
