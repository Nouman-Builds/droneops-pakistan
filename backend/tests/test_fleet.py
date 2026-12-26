"""Step 2 tests: fleet CRUD, validation, RBAC, maintenance (SQE evidence)."""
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


ADMIN = ("admin@droneops.pk", "Admin@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")


def test_admin_creates_and_lists_drone(client):
    h = headers(client, *ADMIN)
    r = client.post("/api/drones", headers=h, json={
        "code": "d-101", "name": "Surveyor One", "model": "X2",
        "battery_percent": 90, "battery_health": 95,
        "max_flight_minutes": 40, "payload_capacity_kg": 2, "status": "available"})
    assert r.status_code == 201
    assert r.json()["code"] == "D-101"  # normalised
    drones = client.get("/api/drones", headers=h).json()
    assert any(d["code"] == "D-101" for d in drones)


def test_duplicate_code_conflicts(client):
    h = headers(client, *ADMIN)
    r = client.post("/api/drones", headers=h, json={"code": "D-101", "name": "Copy"})
    assert r.status_code == 409


def test_battery_boundary_validation(client):
    h = headers(client, *ADMIN)
    for bad in (-1, 101):
        r = client.post("/api/drones", headers=h, json={
            "code": f"D-BAD{bad}", "name": "Bad", "battery_percent": bad})
        assert r.status_code == 422
    for ok in (0, 100):
        r = client.post("/api/drones", headers=h, json={
            "code": f"D-OK{ok}", "name": "Edge", "battery_percent": ok})
        assert r.status_code == 201


def test_operator_can_view_but_not_create(client):
    h = headers(client, *OPERATOR)
    assert client.get("/api/drones", headers=h).status_code == 200
    assert client.post("/api/drones", headers=h,
                       json={"code": "D-999", "name": "Nope"}).status_code == 403


def test_update_battery_and_search_filter(client):
    h = headers(client, *ADMIN)
    drone = client.get("/api/drones?search=Surveyor", headers=h).json()[0]
    r = client.patch(f"/api/drones/{drone['id']}", headers=h, json={"battery_percent": 20})
    assert r.status_code == 200 and r.json()["battery_percent"] == 20
    # Instructor scenario: changed battery is what later calculations will read.
    again = client.get(f"/api/drones/{drone['id']}", headers=h).json()
    assert again["battery_percent"] == 20
    maint = client.get("/api/drones?status=maintenance", headers=h).json()
    assert maint and all(d["status"] == "maintenance" for d in maint)


def test_maintenance_record_and_deactivate(client):
    h = headers(client, *ADMIN)
    drone = client.get("/api/drones?search=D-101", headers=h).json()[0]
    r = client.post(f"/api/drones/{drone['id']}/maintenance", headers=h,
                    json={"description": "Replaced propellers and calibrated compass"})
    assert r.status_code == 201
    records = client.get(f"/api/drones/{drone['id']}/maintenance", headers=h).json()
    assert len(records) == 1
    r = client.delete(f"/api/drones/{drone['id']}", headers=h)
    assert r.status_code == 200 and r.json()["is_active"] is False
    active = client.get("/api/drones", headers=h).json()
    assert all(d["code"] != "D-101" for d in active)
