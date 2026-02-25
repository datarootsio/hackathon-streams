"""Data models for GTFS-Realtime feed entities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Union


@dataclass(frozen=True)
class Position:
    latitude: float
    longitude: float
    bearing: float | None = None
    speed: float | None = None


@dataclass(frozen=True)
class StopTimeUpdate:
    stop_id: str
    stop_sequence: int | None
    arrival_delay: int | None  # seconds
    departure_delay: int | None  # seconds
    arrival_time: int | None  # unix timestamp
    departure_time: int | None  # unix timestamp


@dataclass(frozen=True)
class VehiclePosition:
    """Real-time position of a vehicle."""

    feed_id: str
    vehicle_id: str
    trip_id: str | None
    route_id: str | None
    position: Position | None
    current_status: str | None
    timestamp: datetime | None
    occupancy_status: str | None

    @classmethod
    def from_entity(cls, entity, feed_id: str) -> "VehiclePosition":
        vp = entity.vehicle
        pos = vp.position
        position = None
        if pos:
            position = Position(
                latitude=pos.latitude,
                longitude=pos.longitude,
                bearing=pos.bearing if pos.bearing else None,
                speed=pos.speed if pos.speed else None,
            )

        ts = None
        if vp.timestamp:
            ts = datetime.fromtimestamp(vp.timestamp, tz=timezone.utc)

        # Decode enum names
        status_map = {0: "INCOMING_AT", 1: "STOPPED_AT", 2: "IN_TRANSIT_TO"}
        occupancy_map = {
            0: "EMPTY",
            1: "MANY_SEATS_AVAILABLE",
            2: "FEW_SEATS_AVAILABLE",
            3: "STANDING_ROOM_ONLY",
            4: "CRUSHED_STANDING_ROOM_ONLY",
            5: "FULL",
            6: "NOT_ACCEPTING_PASSENGERS",
        }

        return cls(
            feed_id=feed_id,
            vehicle_id=vp.vehicle.id if vp.vehicle else entity.id,
            trip_id=vp.trip.trip_id if vp.trip else None,
            route_id=vp.trip.route_id if vp.trip else None,
            position=position,
            current_status=status_map.get(vp.current_status),
            timestamp=ts,
            occupancy_status=occupancy_map.get(vp.occupancy_status),
        )


@dataclass(frozen=True)
class TripUpdate:
    """Real-time trip update with stop time predictions."""

    feed_id: str
    trip_id: str
    route_id: str | None
    vehicle_id: str | None
    stop_time_updates: tuple[StopTimeUpdate, ...]
    timestamp: datetime | None

    @classmethod
    def from_entity(cls, entity, feed_id: str) -> "TripUpdate":
        tu = entity.trip_update
        ts = None
        if tu.timestamp:
            ts = datetime.fromtimestamp(tu.timestamp, tz=timezone.utc)

        updates = []
        for stu in tu.stop_time_update:
            updates.append(
                StopTimeUpdate(
                    stop_id=stu.stop_id,
                    stop_sequence=stu.stop_sequence if stu.HasField("stop_sequence") else None,
                    arrival_delay=stu.arrival.delay if stu.HasField("arrival") else None,
                    departure_delay=stu.departure.delay if stu.HasField("departure") else None,
                    arrival_time=stu.arrival.time if stu.HasField("arrival") else None,
                    departure_time=stu.departure.time if stu.HasField("departure") else None,
                )
            )

        return cls(
            feed_id=feed_id,
            trip_id=tu.trip.trip_id,
            route_id=tu.trip.route_id if tu.trip.route_id else None,
            vehicle_id=tu.vehicle.id if tu.vehicle else None,
            stop_time_updates=tuple(updates),
            timestamp=ts,
        )


@dataclass(frozen=True)
class ServiceAlert:
    """Real-time service alert (disruptions, advisories)."""

    feed_id: str
    alert_id: str
    cause: str | None
    effect: str | None
    header: str
    description: str
    active_period: tuple[tuple[int, int], ...]  # list of (start, end) unix timestamps
    route_ids: tuple[str, ...]
    stop_ids: tuple[str, ...]

    @classmethod
    def from_entity(cls, entity, feed_id: str) -> "ServiceAlert":
        alert = entity.alert
        cause_map = {
            1: "UNKNOWN_CAUSE",
            2: "OTHER_CAUSE",
            3: "TECHNICAL_PROBLEM",
            4: "STRIKE",
            5: "DEMONSTRATION",
            6: "ACCIDENT",
            7: "HOLIDAY",
            8: "WEATHER",
            9: "MAINTENANCE",
            10: "CONSTRUCTION",
            11: "POLICE_ACTIVITY",
            12: "MEDICAL_EMERGENCY",
        }
        effect_map = {
            1: "NO_SERVICE",
            2: "REDUCED_SERVICE",
            3: "SIGNIFICANT_DELAYS",
            4: "DETOUR",
            5: "ADDITIONAL_SERVICE",
            6: "MODIFIED_SERVICE",
            7: "OTHER_EFFECT",
            8: "UNKNOWN_EFFECT",
            9: "STOP_MOVED",
        }

        header = ""
        description = ""
        for translation in alert.header_text.translation:
            if translation.language in ("en", ""):
                header = translation.text
                break
        for translation in alert.description_text.translation:
            if translation.language in ("en", ""):
                description = translation.text
                break

        periods = tuple((p.start, p.end) for p in alert.active_period)
        route_ids = tuple(ie.route_id for ie in alert.informed_entity if ie.route_id)
        stop_ids = tuple(ie.stop_id for ie in alert.informed_entity if ie.stop_id)

        return cls(
            feed_id=feed_id,
            alert_id=entity.id,
            cause=cause_map.get(alert.cause),
            effect=effect_map.get(alert.effect),
            header=header,
            description=description,
            active_period=periods,
            route_ids=route_ids,
            stop_ids=stop_ids,
        )


GTFSEntity = Union[VehiclePosition, TripUpdate, ServiceAlert]
