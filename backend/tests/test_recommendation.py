"""Step 5 tests: recommendation engine accept/reject reasons (SQE)."""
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


PLANNER = ("planner@droneops.pk", "Planner@123")
ADMIN = ("admin@droneops.pk", "Admin@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")


def make_mission(client, h, title="Rec Test", **overrides):
    payload = {"title": title, "category": "flood_assessment",
               "speed_kmh": 60, "battery_reserve_percent": 20}
    payload.update(overrides)
    r = client.post("/api/missions", headers=h, json=payload)
    assert r.status_code in (200, 201), r.text
    return r.json()


def add_wp(client, h, mission_id, name, lat, lng):
    r = client.post(f"/api/missions/{mission_id}/waypoints", headers=h,
                    json={"name": name, "latitude": lat, "longitude": lng})
    assert r.status_code == 201, r.text
    return r.json()


def short_route(client, h, mission_id):
    add_wp(client, h, mission_id, "Base Lahore", 31.5204, 74.3587)
    add_wp(client, h, mission_id, "River Ravi", 31.5404, 74.3787)


def recommend(client, h, mission_id, **body):
    r = client.post(f"/api/missions/{mission_id}/recommendations",
                    headers=h, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def by_code(result, code):
    return next(c for c in result["candidates"] if c["drone_code"] == code)


def test_best_drone_ranked_and_maintenance_rejected(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, "Rec Short")
    short_route(client, h, m["id"])
    result = recommend(client, h, m["id"])
    assert result["route_ready"] is True
    assert result["best_drone_code"] is not None
    best = result["candidates"][0]
    assert best["eligible"] is True and best["rank"] == 1
    assert best["drone_code"] == result["best_drone_code"]
    assert 0 < best["score"] <= 100
    assert set(best["score_components"]) == {
        "battery_margin", "battery_health", "endurance_headroom"}
    assert best["strengths"]
    # D-003 is seeded in maintenance: rejected with that exact reason.
    d3 = by_code(result, "D-003")
    assert d3["eligible"] is False and d3["rank"] is None
    assert any("maintenance" in r for r in d3["reasons"])
    # Eligible candidates are sorted by score, descending.
    scores = [c["score"] for c in result["candidates"] if c["eligible"]]
    assert scores == sorted(scores, reverse=True)


def test_in_mission_drone_never_recommended(client):
    """Regression for Nouman's Step 3 catch, now at recommendation level."""
    h = headers(client, *PLANNER)
    ah = headers(client, *ADMIN)
    r = client.post("/api/drones", headers=ah, json={
        "code": "D-BUSY5", "name": "Busy Rec", "status": "in_mission",
        "battery_percent": 100, "battery_health": 100,
        "max_flight_minutes": 120, "payload_capacity_kg": 20})
    assert r.status_code in (200, 201), r.text
    m = make_mission(client, h, "Rec Busy")
    short_route(client, h, m["id"])
    result = recommend(client, h, m["id"])
    busy = by_code(result, "D-BUSY5")
    assert busy["eligible"] is False
    assert any("in mission" in reason for reason in busy["reasons"])
    assert result["best_drone_code"] != "D-BUSY5"


def test_payload_gate_rejects_small_drones(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, "Rec Payload")
    short_route(client, h, m["id"])
    # Only D-002 (8 kg) can carry 5 kg, but its battery is 25% with a 20%
    # reserve, so a short route may still pass; small drones must be out.
    result = recommend(client, h, m["id"], required_payload_kg=5)
    for code in ("D-001", "D-004"):  # 2 kg and 4 kg capacity
        c = by_code(result, code)
        assert c["eligible"] is False
        assert any("Payload too small" in r for r in c["reasons"])
    assert result["best_drone_code"] in (None, "D-002")


def test_incomplete_route_recommends_nothing(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, "Rec Empty")
    result = recommend(client, h, m["id"])
    assert result["route_ready"] is False
    assert result["best_drone_id"] is None
    assert all(not c["eligible"] for c in result["candidates"])
    assert all(any("at least 2 waypoints" in r for r in c["reasons"])
               for c in result["candidates"])


def test_long_route_rejects_low_battery(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, "Rec Far")
    add_wp(client, h, m["id"], "Lahore", 31.5204, 74.3587)
    add_wp(client, h, m["id"], "Islamabad", 33.7294, 73.0931)
    result = recommend(client, h, m["id"])
    assert result["best_drone_id"] is None
    weak = by_code(result, "D-002")  # 25% battery
    assert weak["eligible"] is False
    assert any("Battery insufficient" in r or "endurance" in r
               for r in weak["reasons"])


def test_schedule_conflict_rejected(client):
    h = headers(client, *PLANNER)
    window = {"scheduled_start": "2026-12-21T09:00:00",
              "scheduled_end": "2026-12-21T11:00:00"}
    first = make_mission(client, h, "Rec Booked", **window)
    short_route(client, h, first["id"])
    best_code = recommend(client, h, first["id"])["best_drone_code"]
    drone = next(d for d in client.get("/api/drones", headers=h).json()
                 if d["code"] == best_code)
    # Validate + assign the best drone to the first mission.
    r = client.post(f"/api/missions/{first['id']}/transition", headers=h,
                    json={"to_status": "validated"})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/missions/{first['id']}/assign", headers=h,
                    json={"drone_id": drone["id"]})
    assert r.status_code == 200, r.text
    second = make_mission(client, h, "Rec Overlapping", **window)
    short_route(client, h, second["id"])
    result = recommend(client, h, second["id"])
    booked = by_code(result, best_code)
    assert booked["eligible"] is False
    assert any("already booked" in r for r in booked["reasons"])
    assert result["best_drone_code"] != best_code


def test_recommendation_requires_auth_but_all_roles_can_read(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, "Rec Roles")
    short_route(client, h, m["id"])
    assert client.post(f"/api/missions/{m['id']}/recommendations",
                       json={}).status_code == 401
    oh = headers(client, *OPERATOR)
    assert recommend(client, oh, m["id"])["mission_id"] == m["id"]
    assert client.post("/api/missions/999999/recommendations", headers=h,
                       json={}).status_code == 404
