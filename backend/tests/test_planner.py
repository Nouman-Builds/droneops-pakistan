"""Step 4 tests: waypoints, distance/battery engine, feasibility (SQE)."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, engine
from app.main import app
from app.seed import seed
from app.services.planner_service import haversine_km


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    seed()
    return TestClient(app)


def headers(client, email, password):
    token = client.post("/api/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


PLANNER = ("planner@droneops.pk", "Planner@123")
ADMIN = ("admin@droneops.pk", "Admin@123")


def make_mission(client, h, **overrides):
    payload = {"title": "Planner Test", "category": "flood_assessment",
               "speed_kmh": 60, "battery_reserve_percent": 20}
    payload.update(overrides)
    return client.post("/api/missions", headers=h, json=payload).json()


def add_wp(client, h, mission_id, name, lat, lng):
    r = client.post(f"/api/missions/{mission_id}/waypoints", headers=h,
                    json={"name": name, "latitude": lat, "longitude": lng})
    assert r.status_code == 201, r.text
    return r.json()


def test_haversine_known_distance():
    # Lahore -> Islamabad is roughly 265 km great-circle.
    km = haversine_km(31.5204, 74.3587, 33.7294, 73.0931)
    assert 255 < km < 275
    assert haversine_km(31.5, 74.3, 31.5, 74.3) == 0


def test_waypoint_crud_reorder_and_validation(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h)
    a = add_wp(client, h, m["id"], "Base Lahore", 31.5204, 74.3587)
    b = add_wp(client, h, m["id"], "River Ravi", 31.56, 74.30)
    c = add_wp(client, h, m["id"], "Shahdara", 31.60, 74.28)
    # Invalid coordinates rejected
    r = client.post(f"/api/missions/{m['id']}/waypoints", headers=h,
                    json={"name": "Bad", "latitude": 91, "longitude": 74})
    assert r.status_code == 422
    # Reorder
    r = client.put(f"/api/missions/{m['id']}/waypoints/order", headers=h,
                   json={"ordered_ids": [c["id"], a["id"], b["id"]]})
    assert [w["name"] for w in r.json()] == ["Shahdara", "Base Lahore", "River Ravi"]
    # Delete is Admin-only; Admin delete renumbers sequences
    assert client.delete(f"/api/missions/{m['id']}/waypoints/{a['id']}",
                         headers=h).status_code == 403
    assert client.delete(f"/api/missions/{m['id']}/waypoints/{a['id']}",
                         headers=headers(client, *ADMIN)).status_code == 204
    wps = client.get(f"/api/missions/{m['id']}/waypoints", headers=h).json()
    assert [w["sequence"] for w in wps] == [1, 2]


def test_feasible_plan_with_explanation(client):
    h = headers(client, *PLANNER)
    drone = next(d for d in client.get("/api/drones", headers=h).json()
                 if d["code"] == "D-001")  # 90% battery, 40 min, 95% health
    m = make_mission(client, h, title="Short Hop")
    add_wp(client, h, m["id"], "Base", 31.5204, 74.3587)
    add_wp(client, h, m["id"], "Nearby", 31.5404, 74.3787)  # ~3 km away
    plan = client.post(f"/api/missions/{m['id']}/plan", headers=h,
                       json={"drone_id": drone["id"], "return_to_start": True}).json()
    assert plan["feasible"] is True
    assert plan["distance_km"] > 5  # there and back
    assert plan["remaining_battery_percent"] > 20
    assert "feasible" in plan["explanation"]


def test_infeasible_plan_explains_battery(client):
    h = headers(client, *PLANNER)
    weak = next(d for d in client.get("/api/drones", headers=h).json()
                if d["code"] == "D-002")  # 25% battery
    m = make_mission(client, h, title="Too Far")
    add_wp(client, h, m["id"], "Lahore", 31.5204, 74.3587)
    add_wp(client, h, m["id"], "Islamabad", 33.7294, 73.0931)
    plan = client.post(f"/api/missions/{m['id']}/plan", headers=h,
                       json={"drone_id": weak["id"]}).json()
    assert plan["feasible"] is False
    assert any("Battery insufficient" in r for r in plan["reasons"])


def test_missing_waypoints_and_no_drone_reasons(client):
    h = headers(client, *PLANNER)
    m = make_mission(client, h, title="Empty Route")
    plan = client.post(f"/api/missions/{m['id']}/plan", headers=h, json={}).json()
    assert plan["feasible"] is False
    assert any("at least 2 waypoints" in r for r in plan["reasons"])
    assert any("No drone" in r for r in plan["reasons"])


def test_battery_change_changes_feasibility(client):
    """Instructor scenario: drop battery 90 -> 20, plan must flip."""
    h = headers(client, *PLANNER)
    ah = headers(client, *ADMIN)
    drone = next(d for d in client.get("/api/drones", headers=h).json()
                 if d["code"] == "D-004")
    m = make_mission(client, h, title="Battery Flip")
    add_wp(client, h, m["id"], "Base", 31.5204, 74.3587)
    add_wp(client, h, m["id"], "Point", 31.5704, 74.4087)
    before = client.post(f"/api/missions/{m['id']}/plan", headers=h,
                         json={"drone_id": drone["id"]}).json()
    client.patch(f"/api/drones/{drone['id']}", headers=ah, json={"battery_percent": 20})
    after = client.post(f"/api/missions/{m['id']}/plan", headers=h,
                        json={"drone_id": drone["id"]}).json()
    assert before["feasible"] is True
    assert after["feasible"] is False


def test_in_mission_drone_calculates_with_warning(client):
    """Planner is what-if: busy drone calculates but warns it cannot be assigned."""
    h = headers(client, *PLANNER)
    ah = headers(client, *ADMIN)
    r = client.post("/api/drones", headers=ah, json={
        "code": "D-BUSY2", "name": "Busy Planner", "status": "in_mission",
        "battery_percent": 98, "battery_health": 100, "max_flight_minutes": 40})
    drone = r.json()
    m = make_mission(client, h, title="What If Busy")
    add_wp(client, h, m["id"], "Base", 31.5204, 74.3587)
    add_wp(client, h, m["id"], "Point", 31.5404, 74.3787)
    plan = client.post(f"/api/missions/{m['id']}/plan", headers=h,
                       json={"drone_id": drone["id"]}).json()
    assert plan["distance_km"] > 0
    assert any("what-if" in w for w in plan["warnings"])
