"""Step 10 integration tests: whole journeys across modules (SQE).

Unlike the per-module suites, these follow one story through fleet ->
missions -> planner -> recommendation -> simulator -> analytics ->
quality, asserting each module sees the previous module's real data.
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
OPERATOR = ("operator@droneops.pk", "Operator@123")


def test_full_journey_drone_to_analytics(client):
    ah, ph, oh = (headers(client, *u) for u in (ADMIN, PLANNER, OPERATOR))

    # 1. Admin registers a new drone (instructor-introduced data).
    drone = client.post("/api/drones", headers=ah, json={
        "code": "D-JRN1", "name": "Journey One", "model": "X2",
        "battery_percent": 98, "battery_health": 100,
        "max_flight_minutes": 90, "payload_capacity_kg": 5,
        "status": "available"}).json()

    # 2. Planner creates a mission and route.
    m = client.post("/api/missions", headers=ph, json={
        "title": "Journey Flood Survey", "category": "flood_assessment",
        "speed_kmh": 45, "battery_reserve_percent": 20,
        "scheduled_start": "2026-12-24T09:00:00",
        "scheduled_end": "2026-12-24T10:00:00"}).json()
    for name, lat, lng in (("Base", 31.5204, 74.3587),
                           ("River", 31.5404, 74.3787),
                           ("Town", 31.5304, 74.3987)):
        r = client.post(f"/api/missions/{m['id']}/waypoints", headers=ph,
                        json={"name": name, "latitude": lat, "longitude": lng})
        assert r.status_code == 201, r.text

    # 3. Recommendation must see the brand-new drone and rank it first
    #    (98% battery, 100% health, 90 min endurance beats the seed fleet).
    rec = client.post(f"/api/missions/{m['id']}/recommendations",
                      headers=ph, json={}).json()
    assert rec["best_drone_code"] == "D-JRN1", rec

    # 4. Validate -> assign the recommended drone -> schedule.
    client.post(f"/api/missions/{m['id']}/transition", headers=ph,
                json={"to_status": "validated"})
    r = client.post(f"/api/missions/{m['id']}/assign", headers=ph,
                    json={"drone_id": drone["id"]})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/missions/{m['id']}/transition", headers=ph,
                    json={"to_status": "scheduled"})
    assert r.status_code == 200, r.text

    before = client.get("/api/analytics/dashboard", headers=ph).json()

    # 5. Operator flies it in the simulator to completion.
    r = client.post(f"/api/missions/{m['id']}/simulation/start",
                    headers=oh, json={})
    assert r.status_code == 200, r.text
    client.post(f"/api/missions/{m['id']}/simulation/progress", headers=oh,
                json={"progress_percent": 50, "current_waypoint_index": 1,
                      "battery_remaining_percent": 85})
    r = client.post(f"/api/missions/{m['id']}/simulation/complete",
                    headers=oh, json={"battery_remaining_percent": 72.4})
    assert r.status_code == 200 and r.json()["mission_status"] == "completed"

    # 6. Fleet, missions and analytics all reflect the finished flight.
    fleet = {d["code"]: d for d in client.get("/api/drones", headers=ph).json()}
    assert fleet["D-JRN1"]["status"] == "available"
    assert fleet["D-JRN1"]["battery_percent"] == 72
    mission = client.get(f"/api/missions/{m['id']}", headers=ph).json()
    assert mission["status"] == "completed"

    after = client.get("/api/analytics/dashboard", headers=ph).json()
    assert after["missions"]["completed"] == before["missions"]["completed"] + 1
    analytics = client.get("/api/analytics?category=flood_assessment",
                           headers=ph).json()
    assert analytics["missions"]["total_missions"] >= 1
    assert analytics["battery"]["executions_with_battery_data"] >= 1

    # 7. Quality Center metrics respond and stay internally consistent.
    metrics = client.get("/api/quality/metrics", headers=ph).json()
    assert metrics["test_cases"]["total"] >= 9  # seeded automated suites
    assert 0 <= metrics["runs"]["pass_rate_percent"] <= 100
    assert metrics["defects"]["total"] >= 6     # seeded real defect register


def test_scenario_reflects_fleet_change(client):
    ah, ph = headers(client, *ADMIN), headers(client, *PLANNER)
    s = client.post("/api/scenarios", headers=ph, json={
        "title": "Journey Scenario", "category": "flood_assessment"}).json()
    for name, lat, lng, prio in (("Airport", 31.5216, 74.4036, "critical"),
                                 ("Johar Town", 31.4697, 74.2728, "high")):
        r = client.post(f"/api/scenarios/{s['id']}/locations", headers=ph,
                        json={"name": name, "latitude": lat,
                              "longitude": lng, "priority": prio})
        assert r.status_code == 201, r.text

    first = client.post(f"/api/scenarios/{s['id']}/analyze",
                        headers=ph).json()
    first_codes = {a["assigned_drone_code"] for a in first["locations"]
                   if a["assigned_drone_code"]}

    # A stronger drone joins the fleet; rerun must be able to use it,
    # and both runs stay in history for comparison.
    client.post("/api/drones", headers=ah, json={
        "code": "D-JRN2", "name": "Journey Two", "battery_percent": 100,
        "battery_health": 100, "max_flight_minutes": 120,
        "payload_capacity_kg": 10, "status": "available"})
    second = client.post(f"/api/scenarios/{s['id']}/analyze",
                         headers=ph).json()
    second_codes = {a["assigned_drone_code"] for a in second["locations"]
                    if a["assigned_drone_code"]}
    assert "D-JRN2" in second_codes, second
    assert second["covered_locations"] >= first["covered_locations"]

    history = client.get(f"/api/scenarios/{s['id']}/results",
                         headers=ph).json()
    assert len(history) == 2
