"""Step 6 tests: dynamic Scenario Lab analysis + history (SQE)."""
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
ADMIN = ("admin@droneops.pk", "Admin@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")
BASE = {"base_name": "Lahore base", "base_latitude": 31.5204, "base_longitude": 74.3587}


def make_scenario(client, h, title="Lahore flood test"):
    r = client.post("/api/scenarios", headers=h,
                    json={"title": title, "description": "test",
                          "category": "flood_assessment"})
    assert r.status_code == 201, r.text
    return r.json()


def add_location(client, h, sid, name, lat, lng, priority="normal", minutes=5):
    r = client.post(f"/api/scenarios/{sid}/locations", headers=h, json={
        "name": name, "latitude": lat, "longitude": lng, "priority": priority,
        "estimated_duration_minutes": minutes})
    assert r.status_code == 201, r.text
    return r.json()


def set_params(client, h, sid, **overrides):
    payload = {"battery_reserve_percent": 20, "required_payload_kg": 0,
               "speed_kmh": 60, "altitude_m": 120, **BASE}
    payload.update(overrides)
    r = client.put(f"/api/scenarios/{sid}/parameters", headers=h, json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def analyze(client, h, sid):
    r = client.post(f"/api/scenarios/{sid}/analyze", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_create_scenario_locations_and_parameters(client):
    h = headers(client, *PLANNER)
    scenario = make_scenario(client, h)
    assert scenario["location_count"] == 0
    add_location(client, h, scenario["id"], "Shahdara", 31.5654, 74.3010, "high")
    add_location(client, h, scenario["id"], "Ravi bank", 31.5404, 74.3787)
    params = set_params(client, h, scenario["id"], required_payload_kg=1)
    assert params["required_payload_kg"] == 1
    r = client.get(f"/api/scenarios/{scenario['id']}", headers=h)
    assert r.json()["location_count"] == 2
    locs = client.get(f"/api/scenarios/{scenario['id']}/locations", headers=h).json()
    assert locs[0]["name"] == "Shahdara"  # high priority first


def test_analyze_assigns_best_and_rejects_with_reasons(client):
    h = headers(client, *PLANNER)
    scenario = make_scenario(client, h, "Assign test")
    add_location(client, h, scenario["id"], "Near base", 31.5304, 74.3687, "critical")
    set_params(client, h, scenario["id"])
    result = analyze(client, h, scenario["id"])
    assert result["covered_locations"] == 1
    item = result["locations"][0]
    assert item["feasible"] and item["assigned_drone_code"]
    assert item["score"] is not None
    by_code = {c["drone_code"]: c for c in item["candidates"]}
    # Seeded D-003 is in maintenance and must be rejected with that reason.
    assert not by_code["D-003"]["eligible"]
    assert any("maintenance" in reason for reason in by_code["D-003"]["reasons"])


def test_no_double_assignment_and_uncovered_explained(client):
    h = headers(client, *PLANNER)
    scenario = make_scenario(client, h, "Many locations")
    for i in range(6):
        add_location(client, h, scenario["id"], f"Point {i}",
                     31.5204 + i * 0.01, 74.3587 + i * 0.01)
    set_params(client, h, scenario["id"])
    result = analyze(client, h, scenario["id"])
    assigned = [i["assigned_drone_id"] for i in result["locations"] if i["feasible"]]
    assert len(assigned) == len(set(assigned)), "drone double-assigned in one run"
    for item in result["locations"]:
        if not item["feasible"]:
            assert "No eligible drone" in item["explanation"]


def test_rerun_preserves_history_and_status_change_changes_result(client):
    h = headers(client, *PLANNER)
    ah = headers(client, *ADMIN)
    scenario = make_scenario(client, h, "History test")
    add_location(client, h, scenario["id"], "Only point", 31.5304, 74.3687)
    set_params(client, h, scenario["id"])
    first = analyze(client, h, scenario["id"])
    first_drone = first["locations"][0]["assigned_drone_id"]
    assert first_drone
    # Take the winning drone out of service; rerun must pick someone else
    # (or leave uncovered) and both runs must stay in history.
    r = client.patch(f"/api/drones/{first_drone}", headers=ah,
                     json={"status": "maintenance"})
    assert r.status_code == 200, r.text
    try:
        second = analyze(client, h, scenario["id"])
        assert second["locations"][0]["assigned_drone_id"] != first_drone
        history = client.get(f"/api/scenarios/{scenario['id']}/results",
                             headers=h).json()
        assert len(history) == 2
        assert history[0]["result_id"] == second["result_id"]  # newest first
        assert history[1]["assignments"][0]["drone_id"] == first_drone
    finally:
        client.patch(f"/api/drones/{first_drone}", headers=ah,
                     json={"status": "available"})


def test_invalid_coordinates_and_empty_locations(client):
    h = headers(client, *PLANNER)
    scenario = make_scenario(client, h, "Validation test")
    r = client.post(f"/api/scenarios/{scenario['id']}/locations", headers=h, json={
        "name": "Bad point", "latitude": 123, "longitude": 74.0})
    assert r.status_code == 422
    r = client.post(f"/api/scenarios/{scenario['id']}/analyze", headers=h)
    assert r.status_code == 409
    assert "at least one location" in r.json()["detail"]


def test_operator_read_only_and_update_delete(client):
    h = headers(client, *PLANNER)
    oh = headers(client, *OPERATOR)
    scenario = make_scenario(client, h, "RBAC test")
    assert client.get("/api/scenarios", headers=oh).status_code == 200
    assert client.post("/api/scenarios", headers=oh,
                       json={"title": "Operator scenario"}).status_code == 403
    assert client.post(f"/api/scenarios/{scenario['id']}/analyze",
                       headers=oh).status_code == 403
    r = client.patch(f"/api/scenarios/{scenario['id']}", headers=h,
                     json={"title": "RBAC test renamed"})
    assert r.json()["title"] == "RBAC test renamed"
    loc = add_location(client, h, scenario["id"], "Temp point", 31.53, 74.36)
    # Delete is Admin-only (Planner needs one-time approved access).
    assert client.delete(
        f"/api/scenarios/{scenario['id']}/locations/{loc['id']}",
        headers=h).status_code == 403
    ah = headers(client, *ADMIN)
    assert client.delete(
        f"/api/scenarios/{scenario['id']}/locations/{loc['id']}",
        headers=ah).status_code == 200
    assert client.delete(f"/api/scenarios/{scenario['id']}",
                         headers=h).status_code == 403
    assert client.delete(f"/api/scenarios/{scenario['id']}",
                         headers=ah).status_code == 200
    assert client.get(f"/api/scenarios/{scenario['id']}",
                      headers=h).status_code == 404
