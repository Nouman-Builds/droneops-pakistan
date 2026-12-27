"""Step 3 tests: mission CRUD, lifecycle, assignment rules (SQE evidence)."""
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
    token = client.post("/api/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


PLANNER = ("planner@droneops.pk", "Planner@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")


def make_mission(client, h, **overrides):
    payload = {"title": "Sindh Flood Assessment", "category": "flood_assessment",
               "priority": "high", "battery_reserve_percent": 20}
    payload.update(overrides)
    r = client.post("/api/missions", headers=h, json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_and_lifecycle_happy_path(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, scheduled_start="2026-12-20T09:00:00",
                     scheduled_end="2026-12-20T10:00:00")
    assert m["status"] == "created"
    r = client.post(f"/api/missions/{m['id']}/transition", headers=h,
                    json={"to_status": "validated"})
    assert r.status_code == 200 and r.json()["status"] == "validated"


def test_invalid_transition_rejected(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, title="Jump Test")
    r = client.post(f"/api/missions/{m['id']}/transition", headers=h,
                    json={"to_status": "running"})
    assert r.status_code == 409
    assert "Invalid transition" in r.json()["detail"]


def test_assign_requires_validation_and_available_drone(client):
    h = headers(client, *PLANNER)
    drones = client.get("/api/drones", headers=h).json()
    available = next(d for d in drones if d["status"] == "available")
    maintenance = next(d for d in drones if d["status"] == "maintenance")
    m = make_mission(client, h, title="Assign Test")
    # Not validated yet
    r = client.post(f"/api/missions/{m['id']}/assign", headers=h,
                    json={"drone_id": available["id"]})
    assert r.status_code == 409
    client.post(f"/api/missions/{m['id']}/transition", headers=h,
                json={"to_status": "validated"})
    # Maintenance drone rejected with explanation
    r = client.post(f"/api/missions/{m['id']}/assign", headers=h,
                    json={"drone_id": maintenance["id"]})
    assert r.status_code == 409 and "maintenance" in r.json()["detail"]
    # Available drone works
    r = client.post(f"/api/missions/{m['id']}/assign", headers=h,
                    json={"drone_id": available["id"]})
    assert r.status_code == 200
    assert r.json()["status"] == "assigned"
    assert r.json()["drone_code"] == available["code"]


def test_overlapping_assignment_blocked(client):
    h = headers(client, *PLANNER)
    drone = next(d for d in client.get("/api/drones", headers=h).json()
                 if d["status"] == "available")
    window = {"scheduled_start": "2026-12-21T09:00:00",
              "scheduled_end": "2026-12-21T10:00:00"}
    first = make_mission(client, h, title="First Booking", **window)
    second = make_mission(client, h, title="Overlapping Booking", **window)
    for m in (first, second):
        client.post(f"/api/missions/{m['id']}/transition", headers=h,
                    json={"to_status": "validated"})
    assert client.post(f"/api/missions/{first['id']}/assign", headers=h,
                       json={"drone_id": drone["id"]}).status_code == 200
    r = client.post(f"/api/missions/{second['id']}/assign", headers=h,
                    json={"drone_id": drone["id"]})
    assert r.status_code == 409 and "already booked" in r.json()["detail"]


def test_duplicate_cancel_and_operator_readonly(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, title="Duplicate Me")
    copy = client.post(f"/api/missions/{m['id']}/duplicate", headers=h)
    assert copy.status_code == 201
    assert copy.json()["title"].endswith("(copy)")
    assert copy.json()["status"] == "created"
    r = client.post(f"/api/missions/{copy.json()['id']}/transition", headers=h,
                    json={"to_status": "cancelled"})
    assert r.status_code == 200
    # Final state: no further transitions
    r = client.post(f"/api/missions/{copy.json()['id']}/transition", headers=h,
                    json={"to_status": "validated"})
    assert r.status_code == 409
    oh = headers(client, *OPERATOR)
    assert client.get("/api/missions", headers=oh).status_code == 200
    assert client.post("/api/missions", headers=oh, json={
        "title": "Operator Mission", "category": "agriculture"}).status_code == 403


def test_schedule_validation_and_events(client):
    h = headers(client, *PLANNER)
    r = client.post("/api/missions", headers=h, json={
        "title": "Bad Window", "category": "agriculture",
        "scheduled_start": "2026-12-22T10:00:00",
        "scheduled_end": "2026-12-22T09:00:00"})
    assert r.status_code == 409
    m = make_mission(client, h, title="Event Trail")
    events = client.get(f"/api/missions/{m['id']}/events", headers=h).json()
    assert events and events[0]["event_type"] == "created"


def test_in_mission_drone_cannot_be_assigned(client):
    """Regression: D-03 was 'in_mission' yet assignable (found by Nouman)."""
    h = headers(client, *PLANNER)
    r = client.post("/api/drones", headers=headers(client, "admin@droneops.pk", "Admin@123"),
                    json={"code": "D-BUSY", "name": "Busy One", "status": "in_mission",
                          "battery_percent": 98})
    assert r.status_code == 201
    busy = r.json()
    m = make_mission(client, h, title="Busy Drone Test")
    client.post(f"/api/missions/{m['id']}/transition", headers=h,
                json={"to_status": "validated"})
    r = client.post(f"/api/missions/{m['id']}/assign", headers=h,
                    json={"drone_id": busy["id"]})
    assert r.status_code == 409
    assert "in mission" in r.json()["detail"]


def test_drone_status_syncs_with_mission_lifecycle(client):
    """Regression: Fleet status never changed on Start/Complete, so a
    finished drone stayed 'in_mission' and a flying one stayed 'available'."""
    h = headers(client, *PLANNER)
    admin = headers(client, "admin@droneops.pk", "Admin@123")
    drone = client.post("/api/drones", headers=admin, json={
        "code": "D-SYNC", "name": "Sync One", "status": "available",
        "battery_percent": 95}).json()
    m = make_mission(client, h, title="Status Sync Test",
                     scheduled_start="2026-12-23T09:00:00",
                     scheduled_end="2026-12-23T10:00:00")

    def drone_status():
        return next(d["status"] for d in client.get("/api/drones", headers=h).json()
                    if d["id"] == drone["id"])

    def go(to_status):
        r = client.post(f"/api/missions/{m['id']}/transition", headers=h,
                        json={"to_status": to_status})
        assert r.status_code == 200, r.text

    go("validated")
    assert client.post(f"/api/missions/{m['id']}/assign", headers=h,
                       json={"drone_id": drone["id"]}).status_code == 200
    assert drone_status() == "available"  # booked, not flying yet
    go("scheduled")
    # Operating is Operator/Admin, not Planner.
    oh = headers(client, *OPERATOR)
    assert client.post(f"/api/missions/{m['id']}/transition", headers=h,
                       json={"to_status": "running"}).status_code == 403
    assert client.post(f"/api/missions/{m['id']}/transition", headers=oh,
                       json={"to_status": "running"}).status_code == 200
    assert drone_status() == "in_mission"
    assert client.post(f"/api/missions/{m['id']}/transition", headers=oh,
                       json={"to_status": "completed"}).status_code == 200
    assert drone_status() == "available"
