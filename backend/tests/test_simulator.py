"""Step 7 tests: 2D simulator execution lifecycle (SQE evidence)."""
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
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


PLANNER = ("planner@droneops.pk", "Planner@123")
ADMIN = ("admin@droneops.pk", "Admin@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")


def make_drone(client, code, battery=90, health=95, minutes=40, status="available"):
    h = headers(client, *ADMIN)
    r = client.post("/api/drones", headers=h, json={
        "code": code, "name": f"Sim {code}", "status": status,
        "battery_percent": battery, "battery_health": health,
        "max_flight_minutes": minutes, "payload_capacity_kg": 2})
    assert r.status_code == 201, r.text
    return r.json()


def scheduled_mission(client, drone_id, title="Sim Mission", waypoints=3,
                      reserve=20, far=False):
    """Mission walked honestly: created -> validated -> assigned -> scheduled."""
    h = headers(client, *PLANNER)
    m = client.post("/api/missions", headers=h, json={
        "title": title, "category": "flood_assessment", "speed_kmh": 45,
        "battery_reserve_percent": reserve,
        "scheduled_start": "2026-12-23T09:00:00",
        "scheduled_end": "2026-12-23T10:00:00"}).json()
    points = ([(31.5204, 74.3587), (33.7294, 73.0931)] if far else
              [(31.5204, 74.3587), (31.5404, 74.3787), (31.5304, 74.3987)])
    for i, (lat, lng) in enumerate(points[:waypoints]):
        r = client.post(f"/api/missions/{m['id']}/waypoints", headers=h,
                        json={"name": f"P{i + 1}", "latitude": lat, "longitude": lng})
        assert r.status_code == 201, r.text
    client.post(f"/api/missions/{m['id']}/transition", headers=h,
                json={"to_status": "validated"})
    r = client.post(f"/api/missions/{m['id']}/assign", headers=h,
                    json={"drone_id": drone_id})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/missions/{m['id']}/transition", headers=h,
                    json={"to_status": "scheduled"})
    assert r.status_code == 200, r.text
    return m


def drone_state(client, drone_id):
    h = headers(client, *PLANNER)
    return next(d for d in client.get("/api/drones", headers=h).json()
                if d["id"] == drone_id)


def test_start_progress_pause_resume_complete(client):
    drone = make_drone(client, "D-SIM1", battery=90)
    m = scheduled_mission(client, drone["id"])
    h = headers(client, *OPERATOR)  # operator is the natural simulator role

    r = client.post(f"/api/missions/{m['id']}/simulation/start", headers=h, json={})
    assert r.status_code == 200, r.text
    sim = r.json()
    assert sim["result"] == "running" and sim["mission_status"] == "running"
    assert sim["drone_status"] == "in_mission"
    assert sim["distance_km"] > 0 and sim["duration_minutes"] > 0
    assert drone_state(client, drone["id"])["status"] == "in_mission"

    r = client.post(f"/api/missions/{m['id']}/simulation/progress", headers=h,
                    json={"progress_percent": 50, "current_waypoint_index": 1,
                          "battery_remaining_percent": 70})
    assert r.status_code == 200 and r.json()["progress_percent"] == 50
    # Progress cannot go backwards
    r = client.post(f"/api/missions/{m['id']}/simulation/progress", headers=h,
                    json={"progress_percent": 40, "current_waypoint_index": 1,
                          "battery_remaining_percent": 72})
    assert r.status_code == 409

    r = client.post(f"/api/missions/{m['id']}/simulation/pause", headers=h)
    assert r.status_code == 200 and r.json()["result"] == "paused"
    r = client.post(f"/api/missions/{m['id']}/simulation/progress", headers=h,
                    json={"progress_percent": 60, "current_waypoint_index": 2,
                          "battery_remaining_percent": 65})
    assert r.status_code == 409  # paused: resume first
    r = client.post(f"/api/missions/{m['id']}/simulation/resume", headers=h)
    assert r.status_code == 200 and r.json()["result"] == "running"

    r = client.post(f"/api/missions/{m['id']}/simulation/complete", headers=h,
                    json={"battery_remaining_percent": 55.4})
    assert r.status_code == 200, r.text
    done = r.json()
    assert done["result"] == "completed" and done["mission_status"] == "completed"
    assert done["progress_percent"] == 100 and done["finished_at"]
    after = drone_state(client, drone["id"])
    assert after["status"] == "available"
    assert after["battery_percent"] == 55  # simulated remaining, rounded
    events = client.get(f"/api/missions/{m['id']}/events", headers=h).json()
    types = [e["event_type"] for e in events]
    assert "simulation_started" in types and "simulation_completed" in types


def test_start_rejected_wrong_status_no_waypoints_and_no_go(client):
    ph = headers(client, *PLANNER)
    h = headers(client, *OPERATOR)  # operating role
    # Planner cannot operate the simulator.
    assert client.post("/api/missions/1/simulation/start", headers=ph,
                       json={}).status_code == 403
    drone = make_drone(client, "D-SIM2")
    # Created (not scheduled) mission cannot simulate
    m = client.post("/api/missions", headers=ph, json={
        "title": "Not Scheduled", "category": "flood_assessment"}).json()
    r = client.post(f"/api/missions/{m['id']}/simulation/start", headers=h, json={})
    assert r.status_code == 409 and "scheduled" in r.json()["detail"]

    # Scheduled but only 1 waypoint
    m1 = scheduled_mission(client, drone["id"], title="One Waypoint", waypoints=1)
    r = client.post(f"/api/missions/{m1['id']}/simulation/start", headers=h, json={})
    assert r.status_code == 409 and "2 waypoints" in r.json()["detail"]

    # NO-GO: Lahore -> Islamabad return trip far beyond battery/endurance
    weak = make_drone(client, "D-SIM3", battery=30, minutes=20)
    m2 = scheduled_mission(client, weak["id"], title="Too Far", waypoints=2, far=True)
    r = client.post(f"/api/missions/{m2['id']}/simulation/start", headers=h, json={})
    assert r.status_code == 409 and "NO-GO" in r.json()["detail"]
    # Mission stays scheduled, drone stays available — nothing half-started
    mission = client.get(f"/api/missions/{m2['id']}", headers=ph).json()
    assert mission["status"] == "scheduled"
    assert drone_state(client, weak["id"])["status"] == "available"


def test_abort_marks_failed_and_frees_drone(client):
    drone = make_drone(client, "D-SIM4", battery=90)
    m = scheduled_mission(client, drone["id"], title="Abort Mission")
    h = headers(client, *OPERATOR)
    client.post(f"/api/missions/{m['id']}/simulation/start", headers=h, json={})
    client.post(f"/api/missions/{m['id']}/simulation/progress", headers=h,
                json={"progress_percent": 25, "current_waypoint_index": 1,
                      "battery_remaining_percent": 80})
    r = client.post(f"/api/missions/{m['id']}/simulation/abort", headers=h,
                    json={"battery_remaining_percent": 80,
                          "reason": "Operator stopped the simulation"})
    assert r.status_code == 200, r.text
    assert r.json()["result"] == "aborted"
    assert r.json()["mission_status"] == "failed"
    after = drone_state(client, drone["id"])
    assert after["status"] == "available" and after["battery_percent"] == 80
    events = client.get(f"/api/missions/{m['id']}/events", headers=h).json()
    assert "simulation_aborted" in [e["event_type"] for e in events]
    # No active simulation remains to complete
    r = client.post(f"/api/missions/{m['id']}/simulation/complete", headers=h, json={})
    assert r.status_code == 409


def test_simulator_requires_authentication(client):
    drone = make_drone(client, "D-SIM5")
    m = scheduled_mission(client, drone["id"], title="Auth Mission")
    assert client.post(f"/api/missions/{m['id']}/simulation/start",
                       json={}).status_code == 401
    assert client.get(f"/api/missions/{m['id']}/simulation").status_code == 401
    # Authenticated view works even before any run (null, not an error)
    h = headers(client, *OPERATOR)
    r = client.get(f"/api/missions/{m['id']}/simulation", headers=h)
    assert r.status_code == 200 and r.json() is None
