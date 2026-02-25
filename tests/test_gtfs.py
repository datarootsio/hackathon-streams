"""Tests for GTFS-Realtime models."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from streams.gtfs.models import VehiclePosition, TripUpdate, ServiceAlert, Position, StopTimeUpdate


def _make_vehicle_entity(vehicle_id="bus_001", lat=40.7, lon=-74.0, trip_id="trip_1", route_id="M1"):
    entity = MagicMock()
    entity.id = vehicle_id
    entity.HasField.side_effect = lambda f: f == "vehicle"

    vp = entity.vehicle
    vp.vehicle.id = vehicle_id
    vp.trip.trip_id = trip_id
    vp.trip.route_id = route_id
    vp.position.latitude = lat
    vp.position.longitude = lon
    vp.position.bearing = 180.0
    vp.position.speed = 30.0
    vp.current_status = 2  # IN_TRANSIT_TO
    vp.timestamp = 1700000000
    vp.occupancy_status = 1  # MANY_SEATS_AVAILABLE

    return entity


def _make_trip_entity(trip_id="trip_1", route_id="M1"):
    entity = MagicMock()
    entity.id = trip_id
    entity.HasField.side_effect = lambda f: f == "trip_update"

    tu = entity.trip_update
    tu.trip.trip_id = trip_id
    tu.trip.route_id = route_id
    tu.vehicle.id = "bus_001"
    tu.timestamp = 1700000000

    stu = MagicMock()
    stu.stop_id = "stop_42"
    stu.HasField.side_effect = lambda f: f in ("stop_sequence", "arrival", "departure")
    stu.stop_sequence = 5
    stu.arrival.delay = 120
    stu.arrival.time = 1700001000
    stu.departure.delay = 90
    stu.departure.time = 1700001060

    tu.stop_time_update = [stu]

    return entity


def _make_alert_entity(alert_id="alert_001"):
    entity = MagicMock()
    entity.id = alert_id
    entity.HasField.side_effect = lambda f: f == "alert"

    alert = entity.alert
    alert.cause = 8  # WEATHER
    alert.effect = 3  # SIGNIFICANT_DELAYS

    header_trans = MagicMock()
    header_trans.language = "en"
    header_trans.text = "Delays due to weather"
    alert.header_text.translation = [header_trans]

    desc_trans = MagicMock()
    desc_trans.language = "en"
    desc_trans.text = "Expect delays of 15-30 minutes on all lines"
    alert.description_text.translation = [desc_trans]

    period = MagicMock()
    period.start = 1700000000
    period.end = 1700010000
    alert.active_period = [period]

    route_entity = MagicMock()
    route_entity.route_id = "M1"
    route_entity.stop_id = ""
    stop_entity = MagicMock()
    stop_entity.route_id = ""
    stop_entity.stop_id = "stop_42"
    alert.informed_entity = [route_entity, stop_entity]

    return entity


def test_vehicle_position_from_entity():
    entity = _make_vehicle_entity()
    vp = VehiclePosition.from_entity(entity, "mta")

    assert vp.feed_id == "mta"
    assert vp.vehicle_id == "bus_001"
    assert vp.trip_id == "trip_1"
    assert vp.route_id == "M1"
    assert vp.current_status == "IN_TRANSIT_TO"
    assert vp.occupancy_status == "MANY_SEATS_AVAILABLE"
    assert isinstance(vp.timestamp, datetime)
    assert vp.position is not None
    assert abs(vp.position.latitude - 40.7) < 0.001
    assert abs(vp.position.longitude - (-74.0)) < 0.001


def test_vehicle_position_frozen():
    entity = _make_vehicle_entity()
    vp = VehiclePosition.from_entity(entity, "mta")
    with pytest.raises(Exception):
        vp.vehicle_id = "other"  # type: ignore


def test_trip_update_from_entity():
    entity = _make_trip_entity()
    tu = TripUpdate.from_entity(entity, "mta")

    assert tu.feed_id == "mta"
    assert tu.trip_id == "trip_1"
    assert tu.route_id == "M1"
    assert tu.vehicle_id == "bus_001"
    assert len(tu.stop_time_updates) == 1
    assert isinstance(tu.timestamp, datetime)

    stu = tu.stop_time_updates[0]
    assert stu.stop_id == "stop_42"
    assert stu.arrival_delay == 120


def test_service_alert_from_entity():
    entity = _make_alert_entity()
    alert = ServiceAlert.from_entity(entity, "mta")

    assert alert.feed_id == "mta"
    assert alert.alert_id == "alert_001"
    assert alert.cause == "WEATHER"
    assert alert.effect == "SIGNIFICANT_DELAYS"
    assert "weather" in alert.header.lower()
    assert len(alert.active_period) == 1
    assert alert.route_ids == ("M1",)
    assert alert.stop_ids == ("stop_42",)


def test_service_alert_frozen():
    entity = _make_alert_entity()
    alert = ServiceAlert.from_entity(entity, "mta")
    with pytest.raises(Exception):
        alert.header = "changed"  # type: ignore
