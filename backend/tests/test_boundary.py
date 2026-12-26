"""Step 10 boundary tests: exact edges of every validated range (SQE).

Each test sits ON a boundary (valid) and one step beyond it (422/409),
so an off-by-one in validation cannot pass silently.
"""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, engine
from app.main import app
from app.seed import seed


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    seed()
    return TestClient(app)


def headers(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


ADMIN = ("admin@droneops.pk", "Admin@123")
PLANNER = ("planner@droneops.pk", "Planner@123")


def make_drone(client, code, **over):
    h = headers(client, *ADMIN)
    body = {"code": code, "name": f"Boundary {code}", "status": "available",
            "battery_percent": 95, "battery_health": 100,
            "max_flight_minutes": 60, "payload_capacity_kg": 2}
    body.update(over)
    return client.post("/api/drones", headers=h, json=body)


def make_mission(client, title, **over):
    h = headers(client, *PLANNER)
    body = {"title": title, "category": "flood_assessment", "speed_kmh": 45,
            "battery_reserve_percent": 20}
    body.update(over)
    return client.post("/api/missions", headers=h, json=body)


def add_wp(client, mission_id, lat, lng, name="P"):
    h = headers(client, *PLANNER)
    return client.post(f"/api/missions/{mission_id}/waypoints", headers=h,
                       json={"name": name, "latitude": lat, "longitude": lng})


def test_battery_and_health_exact_edges(client):
    for field, code in (("battery_percent", "D-BB"), ("battery_health", "D-BH")):
        for ok in (0, 100):
            r = make_drone(client, f"{code}{ok}", **{field: ok})
            assert r.status_code == 201, (field, ok, r.text)
        for bad in (-1, 101):
            r = make_drone(client, f"{code}X{bad}", **{field: bad})
            assert r.status_code == 422, (field, bad)


def test_coordinate_extremes(client):
    m = make_mission(client, "Boundary Coords").json()
    for lat, lng in ((90, 180), (-90, -180), (0, 0)):
        assert add_wp(client, m["id"], lat, lng).status_code == 201, (lat, lng)
    for lat, lng in ((90.0001, 0), (-90.0001, 0), (0, 180.0001), (0, -180.0001)):
        assert add_wp(client, m["id"], lat, lng).status_code == 422, (lat, lng)


def test_reserve_edges(client):
    # Reserve is capped at 90 by design (a 100% reserve can never fly).
    for ok in (0, 90):
        r = make_mission(client, f"Reserve {ok}", battery_reserve_percent=ok)
        assert r.status_code in (200, 201), (ok, r.text)
    for bad in (-1, 91, 100):
        r = make_mission(client, f"Reserve bad {bad}", battery_reserve_percent=bad)
        assert r.status_code == 422, bad


def test_planner_waypoint_count_0_1_2(client):
    h = headers(client, *PLANNER)
    drone = make_drone(client, "D-BWP").json()
    m = make_mission(client, "Waypoint Counts").json()

    def plan():
        r = client.post(f"/api/missions/{m['id']}/plan", headers=h,
                        json={"drone_id": drone["id"], "return_to_start": True})
        assert r.status_code == 200, r.text
        return r.json()

    p0 = plan()
    assert p0["feasible"] is False
    assert any("at least 2 waypoints" in r for r in p0["reasons"])

    add_wp(client, m["id"], 31.5204, 74.3587, "Base")
    p1 = plan()
    assert p1["feasible"] is False
    assert any("at least 2 waypoints" in r for r in p1["reasons"])

    add_wp(client, m["id"], 31.5404, 74.3787, "River")
    p2 = plan()
    assert p2["feasible"] is True, p2
    assert p2["distance_km"] > 0


def test_empty_scenario_analyze_rejected(client):
    h = headers(client, *PLANNER)
    s = client.post("/api/scenarios", headers=h, json={
        "title": "Empty Scenario", "category": "flood_assessment"}).json()
    r = client.post(f"/api/scenarios/{s['id']}/analyze", headers=h)
    assert r.status_code == 409, r.text


def test_duplicate_drone_code_and_email(client):
    assert make_drone(client, "D-DUP1").status_code == 201
    assert make_drone(client, "d-dup1").status_code == 409  # case-insensitive
    h = headers(client, *ADMIN)
    body = {"email": "dup@droneops.pk", "name": "Dup User",
            "password": "DupPass@123", "role": "operator"}
    assert client.post("/api/users", headers=h, json=body).status_code == 201
    assert client.post("/api/users", headers=h, json=body).status_code == 409


def test_overlapping_mission_booking_blocked(client):
    h = headers(client, *PLANNER)
    drone = make_drone(client, "D-BOVL").json()
    window = {"scheduled_start": "2026-12-24T09:00:00",
              "scheduled_end": "2026-12-24T10:00:00"}

    def booked(title, **over):
        m = make_mission(client, title, **{**window, **over}).json()
        client.post(f"/api/missions/{m['id']}/transition", headers=h,
                    json={"to_status": "validated"})
        return client.post(f"/api/missions/{m['id']}/assign", headers=h,
                           json={"drone_id": drone["id"]})

    assert booked("Overlap First").status_code == 200
    # Same drone, overlapping window: conflict.
    r = booked("Overlap Second", scheduled_start="2026-12-24T09:30:00",
               scheduled_end="2026-12-24T10:30:00")
    assert r.status_code == 409, r.text
    # Same drone, window starting exactly when the first ends: no overlap.
    r = booked("Overlap Adjacent", scheduled_start="2026-12-24T10:00:00",
               scheduled_end="2026-12-24T11:00:00")
    assert r.status_code == 200, r.text


def test_final_states_have_no_transitions(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, "Cancel Me").json()
    r = client.post(f"/api/missions/{m['id']}/transition", headers=h,
                    json={"to_status": "cancelled"})
    assert r.status_code == 200
    for target in ("validated", "scheduled", "running", "completed", "cancelled"):
        r = client.post(f"/api/missions/{m['id']}/transition", headers=h,
                        json={"to_status": target})
        assert r.status_code == 409, target


def test_payload_exactly_equal_vs_above(client):
    h = headers(client, *PLANNER)
    drone = make_drone(client, "D-BPAY", payload_capacity_kg=2).json()
    m = make_mission(client, "Payload Edge").json()
    add_wp(client, m["id"], 31.5204, 74.3587, "Base")
    add_wp(client, m["id"], 31.5404, 74.3787, "River")

    def candidate(required):
        r = client.post(f"/api/missions/{m['id']}/recommendations", headers=h,
                        json={"required_payload_kg": required})
        assert r.status_code == 200, r.text
        return next(c for c in r.json()["candidates"]
                    if c["drone_code"] == "D-BPAY")

    equal = candidate(2)       # exactly at capacity: allowed
    assert equal["eligible"] is True, equal
    above = candidate(2.01)    # one step above: rejected with reason
    assert above["eligible"] is False
    assert any("Payload too small" in r for r in above["reasons"])
