"""GTFS-Realtime stream client (protobuf polling)."""

from __future__ import annotations

import logging

import httpx
from google.transit import gtfs_realtime_pb2

from streams.base import PollingStream
from streams.config import GTFSConfig
from streams.gtfs.models import GTFSEntity, VehiclePosition, TripUpdate, ServiceAlert

logger = logging.getLogger(__name__)


class GTFSStream(PollingStream[GTFSEntity]):
    """
    Streams GTFS-Realtime feed entities (vehicle positions, trip updates,
    service alerts) via protobuf polling.

    Example::

        stream = GTFSStream()
        await stream.start()
        async for event in stream:
            entity = event.payload
            if isinstance(entity, VehiclePosition):
                print(f"Vehicle {entity.vehicle_id} at {entity.position}")
    """

    source_name = "gtfs"
    poll_interval = 30.0

    def __init__(self, config: GTFSConfig | None = None) -> None:
        super().__init__()
        self._config = config or GTFSConfig.from_env()

    async def _fetch_batch(self) -> list[GTFSEntity]:
        headers = {}
        if self._config.api_key:
            headers["x-api-key"] = self._config.api_key

        entities: list[GTFSEntity] = []
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    self._config.feed_url,
                    headers=headers,
                    timeout=30.0,
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                logger.warning("GTFS HTTP error: %s", e)
                return []
            except Exception:
                logger.exception("GTFS request failed")
                return []

            feed = gtfs_realtime_pb2.FeedMessage()
            try:
                feed.ParseFromString(response.content)
            except Exception:
                logger.exception("Failed to parse GTFS protobuf")
                return []

            for entity in feed.entity:
                try:
                    if entity.HasField("vehicle"):
                        entities.append(
                            VehiclePosition.from_entity(entity, self._config.feed_id)
                        )
                    elif entity.HasField("trip_update"):
                        entities.append(
                            TripUpdate.from_entity(entity, self._config.feed_id)
                        )
                    elif entity.HasField("alert"):
                        entities.append(
                            ServiceAlert.from_entity(entity, self._config.feed_id)
                        )
                except Exception:
                    logger.debug("Failed to parse GTFS entity %s", entity.id, exc_info=True)

        return entities

    def _item_id(self, item: GTFSEntity) -> str:
        if isinstance(item, VehiclePosition):
            ts = item.timestamp.isoformat() if item.timestamp else "none"
            return f"vehicle:{item.vehicle_id}:{ts}"
        elif isinstance(item, TripUpdate):
            ts = item.timestamp.isoformat() if item.timestamp else "none"
            return f"trip:{item.trip_id}:{ts}"
        elif isinstance(item, ServiceAlert):
            return f"alert:{item.alert_id}"
        return str(id(item))
