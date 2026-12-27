"""RBAC: plan vs operate, Admin-only delete, one-time access."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, engine
from app.main import app
from app.seed import seed

ADMIN = ("admin@droneops.pk", "Admin@123")
PLANNER = ("planner@droneops.pk", "Planner@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    seed()
    return TestClient(app)


def headers(client, creds):
    r = client.post("/api/auth/login", json={"email": creds[0], "password": creds[1]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_mission(client, h, title):
    r = client.post("/api/missions", headers=h, json={
        "title": title, "category": "flood_assessment",
        "scheduled_start": "2026-12-28T09:00:00",
        "scheduled_end": "2026-12-28T10:00:00"})
    assert r.status_code == 201, r.text
    return r.json()


def test_planner_plans_operator_operates(client):
    ph, oh, ah = headers(client, PLANNER), headers(client, OPERATOR), headers(client, ADMIN)
    m = make_mission(client, ph, "RBAC Mission")
    # Operator cannot plan.
    assert client.post("/api/missions", headers=oh, json={
        "title": "Nope", "category": "agriculture"}).status_code == 403
    assert client.patch(f"/api/missions/{m['id']}", headers=oh,
                        json={"title": "Nope"}).status_code == 403
    assert client.post(f"/api/missions/{m['id']}/transition", headers=oh,
                       json={"to_status": "validated"}).status_code == 403
    # Planner plans: validate, assign, schedule, waypoints.
    assert client.post(f"/api/missions/{m['id']}/transition", headers=ph,
                       json={"to_status": "validated"}).status_code == 200
    drone = next(d for d in client.get("/api/drones", headers=ph).json()
                 if d["status"] == "available")
    assert client.post(f"/api/missions/{m['id']}/assign", headers=oh,
                       json={"drone_id": drone["id"]}).status_code == 403
    assert client.post(f"/api/missions/{m['id']}/assign", headers=ph,
                       json={"drone_id": drone["id"]}).status_code == 200
    for name, lat, lng in (("Base", 31.52, 74.35), ("Point", 31.54, 74.37)):
        assert client.post(f"/api/missions/{m['id']}/waypoints", headers=ph, json={
            "name": name, "latitude": lat, "longitude": lng}).status_code == 201
        assert client.post(f"/api/missions/{m['id']}/waypoints", headers=oh, json={
            "name": name, "latitude": lat, "longitude": lng}).status_code == 403
    assert client.post(f"/api/missions/{m['id']}/transition", headers=ph,
                       json={"to_status": "scheduled"}).status_code == 200
    # Planner cannot operate (transition or simulator); Operator can.
    assert client.post(f"/api/missions/{m['id']}/transition", headers=ph,
                       json={"to_status": "running"}).status_code == 403
    assert client.post(f"/api/missions/{m['id']}/simulation/start",
                       headers=ph, json={}).status_code == 403
    assert client.post(f"/api/missions/{m['id']}/simulation/start",
                       headers=oh, json={}).status_code == 200
    assert client.post(f"/api/missions/{m['id']}/simulation/abort", headers=oh,
                       json={"reason": "RBAC test"}).status_code == 200
    assert ah  # Admin covered in delete tests below.


def test_delete_admin_only_everywhere(client):
    ph, oh = headers(client, PLANNER), headers(client, OPERATOR)
    scenario = client.post("/api/scenarios", headers=ph,
                           json={"title": "Delete Guard"}).json()
    loc = client.post(f"/api/scenarios/{scenario['id']}/locations", headers=ph, json={
        "name": "Temp", "latitude": 31.5, "longitude": 74.3}).json()
    case = client.post("/api/quality/test-cases", headers=ph, json={
        "code": "TC-RBAC", "title": "Delete guard"}).json()
    defect = client.post("/api/quality/defects", headers=ph, json={
        "code": "DEF-RBAC", "title": "Delete guard"}).json()
    drone = client.get("/api/drones", headers=ph).json()[0]
    mission = make_mission(client, ph, "Waypoint Guard")
    wp = client.post(f"/api/missions/{mission['id']}/waypoints", headers=ph, json={
        "name": "Base", "latitude": 31.52, "longitude": 74.35}).json()
    paths = [
        f"/api/drones/{drone['id']}",
        f"/api/missions/{mission['id']}/waypoints/{wp['id']}",
        f"/api/scenarios/{scenario['id']}",
        f"/api/scenarios/{scenario['id']}/locations/{loc['id']}",
        f"/api/quality/test-cases/{case['id']}",
        f"/api/quality/defects/{defect['id']}",
    ]
    for h in (ph, oh):
        for path in paths:
            r = client.delete(path, headers=h)
            assert r.status_code == 403, (path, r.text)
            assert "Admin-only" in r.json()["detail"]


def test_one_time_delete_request_flow(client):
    ph, oh, ah = headers(client, PLANNER), headers(client, OPERATOR), headers(client, ADMIN)
    a = client.post("/api/scenarios", headers=ph, json={"title": "Grant A"}).json()
    b = client.post("/api/scenarios", headers=ph, json={"title": "Grant B"}).json()

    # Admin needs no request; unknown resource rejected.
    assert client.post("/api/access-requests", headers=ah, json={
        "resource_type": "scenario", "resource_id": a["id"]}).status_code == 403
    assert client.post("/api/access-requests", headers=ph, json={
        "resource_type": "scenario", "resource_id": 99999}).status_code == 404

    # Request + duplicate blocked.
    r = client.post("/api/access-requests", headers=ph, json={
        "resource_type": "scenario", "resource_id": a["id"], "reason": "Duplicate entry"})
    assert r.status_code == 201, r.text
    req = r.json()
    assert req["status"] == "pending" and req["resource_label"] == "Grant A"
    assert req["requester_role"] == "planner"
    assert client.post("/api/access-requests", headers=ph, json={
        "resource_type": "scenario", "resource_id": a["id"]}).status_code == 409

    # Admin sees it; Planner/Operator cannot decide.
    admin_list = client.get("/api/access-requests", headers=ah).json()
    assert any(x["id"] == req["id"] and x["status"] == "pending" for x in admin_list)
    assert client.post(f"/api/access-requests/{req['id']}/approve",
                       headers=ph).status_code == 403
    assert client.post(f"/api/access-requests/{req['id']}/approve",
                       headers=oh).status_code == 403
    # Own list only for non-Admin.
    assert all(x["requester_role"] == "operator"
               for x in client.get("/api/access-requests", headers=oh).json())

    # Deny: delete still blocked, can request again.
    assert client.post(f"/api/access-requests/{req['id']}/deny",
                       headers=ah).json()["status"] == "denied"
    assert client.delete(f"/api/scenarios/{a['id']}", headers=ph).status_code == 403
    req2 = client.post("/api/access-requests", headers=ph, json={
        "resource_type": "scenario", "resource_id": a["id"]}).json()

    # Approve: scoped to A only, one use, then auto-revoked (used).
    assert client.post(f"/api/access-requests/{req2['id']}/approve",
                       headers=ah).json()["status"] == "approved"
    assert client.delete(f"/api/scenarios/{b['id']}", headers=ph).status_code == 403
    assert client.delete(f"/api/scenarios/{a['id']}", headers=ph).status_code == 200
    mine = {x["id"]: x for x in client.get("/api/access-requests", headers=ph).json()}
    assert mine[req2["id"]]["status"] == "used" and mine[req2["id"]]["used_at"]
    # Grant does not carry to the next item.
    assert client.delete(f"/api/scenarios/{b['id']}", headers=ph).status_code == 403
    # Decided requests cannot be re-decided.
    assert client.post(f"/api/access-requests/{req2['id']}/approve",
                       headers=ah).status_code == 409


def test_operator_grant_and_admin_direct_delete(client):
    oh, ah = headers(client, OPERATOR), headers(client, ADMIN)
    drone = client.post("/api/drones", headers=ah, json={
        "code": "D-RBAC", "name": "Grant Drone"}).json()
    req = client.post("/api/access-requests", headers=oh, json={
        "resource_type": "drone", "resource_id": drone["id"]}).json()
    assert client.delete(f"/api/drones/{drone['id']}", headers=oh).status_code == 403
    client.post(f"/api/access-requests/{req['id']}/approve", headers=ah)
    r = client.delete(f"/api/drones/{drone['id']}", headers=oh)
    assert r.status_code == 200 and r.json()["is_active"] is False
    # Admin deletes directly, no request needed.
    defect = client.post("/api/quality/defects", headers=ah, json={
        "code": "DEF-ADM", "title": "Admin direct"}).json()
    assert client.delete(f"/api/quality/defects/{defect['id']}",
                         headers=ah).status_code == 200
