"""Step 8 tests: dashboard/analytics/PDF from real records (SQE evidence)."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.models.core import (
    Drone, Execution, MaintenanceRecord, Mission, MissionAssignment,
    MissionStatus,
)
from app.seed import seed

ADMIN = ("admin@droneops.pk", "Admin@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    seed()  # 4 demo drones: 3 available (90/25/76%), 1 maintenance (85%)
    return TestClient(app)


def headers(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_drone(client, code, battery):
    r = client.post("/api/drones", headers=headers(client, *ADMIN), json={
        "code": code, "name": f"Analytics {code}", "status": "available",
        "battery_percent": battery, "battery_health": 95,
        "max_flight_minutes": 40, "payload_capacity_kg": 2})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture(scope="module")
def seeded(client):
    """Known records: +low-battery drone, +deactivated drone, 4 missions
    (2 completed, 1 failed, 1 created), 2 finished executions."""
    low = make_drone(client, "D-LOW", battery=10)   # < 25% -> alert
    off = make_drone(client, "D-OFF", battery=80)
    r = client.delete(f"/api/drones/{off['id']}", headers=headers(client, *ADMIN))
    assert r.status_code == 200, r.text

    db = SessionLocal()
    try:
        now = datetime.utcnow()
        missions = []
        for title, category, status, days_ago in [
            ("Flood A", "flood_assessment", MissionStatus.COMPLETED, 1),
            ("Flood B", "flood_assessment", MissionStatus.COMPLETED, 2),
            ("Flood C", "flood_assessment", MissionStatus.FAILED, 3),
            ("Crop D", "agriculture", MissionStatus.CREATED, 40),
        ]:
            m = Mission(title=title, category=category, status=status,
                        created_at=now - timedelta(days=days_ago))
            db.add(m)
            missions.append(m)
        db.flush()
        for m in missions[:3]:  # finished missions flown by D-LOW
            db.add(MissionAssignment(mission_id=m.id, drone_id=low["id"]))
        db.add_all([
            Execution(mission_id=missions[0].id, drone_id=low["id"],
                      started_at=now - timedelta(days=1),
                      finished_at=now - timedelta(days=1) + timedelta(minutes=30),
                      result="completed", battery_used_percent=40, distance_km=10),
            Execution(mission_id=missions[1].id, drone_id=low["id"],
                      started_at=now - timedelta(days=2),
                      finished_at=now - timedelta(days=2) + timedelta(minutes=60),
                      result="completed", battery_used_percent=60, distance_km=20),
            MaintenanceRecord(drone_id=low["id"], description="Motor check",
                              performed_at=now - timedelta(days=100),
                              next_due_at=now - timedelta(days=1)),  # overdue
        ])
        db.commit()
        return {"low_id": low["id"]}
    finally:
        db.close()


def test_dashboard_counts_match_records_exactly(client, seeded):
    r = client.get("/api/analytics/dashboard", headers=headers(client, *OPERATOR))
    assert r.status_code == 200, r.text
    data = r.json()
    # 4 seeded + D-LOW + D-OFF(deactivated)
    assert data["fleet"] == {"total_drones": 6, "active_drones": 5,
                             "available": 4, "in_mission": 0,
                             "maintenance": 1, "inactive": 1}
    assert data["fleet_utilization_percent"] == 0.0
    m = data["missions"]
    assert m["total_missions"] == 4
    assert m["missions_by_status"]["completed"] == 2
    assert m["missions_by_status"]["failed"] == 1
    assert m["missions_by_status"]["created"] == 1
    assert m["completion_percent"] == 66.67   # 2 / (2+1)
    assert m["failure_percent"] == 33.33
    assert m["completion_of_total_percent"] == 50.0
    assert len(data["recent_missions"]) == 4
    assert data["recent_missions"][0]["title"] == "Flood A"  # newest first
    assert data["recent_missions"][0]["drone_code"] == "D-LOW"


def test_low_battery_and_maintenance_alerts(client, seeded):
    data = client.get("/api/analytics/dashboard",
                      headers=headers(client, *ADMIN)).json()
    low_codes = [a["code"] for a in data["alerts"]["low_battery"]]
    assert low_codes == ["D-LOW"]  # 10% < 25%; seeded 25% is NOT below 25
    reasons = {(a["code"], a["reason"]) for a in data["alerts"]["maintenance"]}
    assert any(code == "D-003" for code, _ in reasons)       # maintenance status
    assert any(code == "D-LOW" and "overdue" in reason
               for code, reason in reasons)                  # overdue record


def test_analytics_math_and_breakdowns(client, seeded):
    data = client.get("/api/analytics", headers=headers(client, *ADMIN)).json()
    assert data["missions"]["total_missions"] == 4
    assert data["average_duration_minutes"] == 45.0  # (30+60)/2 executions
    assert "executions" in data["duration_source"]
    assert data["duration_samples"] == 2
    assert data["battery"]["avg_battery_used_percent"] == 50.0
    assert data["distance"]["total_distance_km"] == 30.0
    by_cat = {c["category"]: c for c in data["by_category"]}
    assert by_cat["flood_assessment"]["total"] == 3
    assert by_cat["flood_assessment"]["completion_percent"] == 66.67
    assert by_cat["agriculture"]["total"] == 1
    low = next(d for d in data["per_drone"] if d["code"] == "D-LOW")
    assert low["assigned_missions"] == 3 and low["completed_missions"] == 2
    assert low["avg_battery_used_percent"] == 50.0
    assert data["maintenance"]["total_records"] == 1
    assert data["maintenance"]["overdue_drones"] == 1


def test_filters_narrow_results(client, seeded):
    h = headers(client, *ADMIN)
    flood = client.get("/api/analytics?category=flood_assessment",
                       headers=h).json()
    assert flood["missions"]["total_missions"] == 3
    completed = client.get("/api/analytics?status=completed", headers=h).json()
    assert completed["missions"]["total_missions"] == 2
    assert completed["missions"]["completion_percent"] == 100.0
    by_drone = client.get(f"/api/analytics?drone_id={seeded['low_id']}",
                          headers=h).json()
    assert by_drone["missions"]["total_missions"] == 3
    recent = client.get(
        f"/api/analytics?date_from={(datetime.utcnow() - timedelta(days=7)).date()}",
        headers=h).json()
    assert recent["missions"]["total_missions"] == 3  # 40-day-old Crop D excluded
    empty = client.get("/api/analytics?category=search_and_rescue",
                       headers=h).json()
    assert empty["missions"]["total_missions"] == 0
    assert empty["missions"]["completion_percent"] == 0.0  # no divide-by-zero
    bad = client.get("/api/analytics?status=bogus", headers=h)
    assert bad.status_code == 422


def test_pdf_report_is_real_pdf(client, seeded):
    r = client.get("/api/analytics/report.pdf", headers=headers(client, *ADMIN))
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf"
    assert "attachment" in r.headers["content-disposition"]
    assert r.content.startswith(b"%PDF")
    assert len(r.content) > 1500  # non-trivial, generated from records
    filtered = client.get("/api/analytics/report.pdf?category=agriculture",
                          headers=headers(client, *OPERATOR))
    assert filtered.status_code == 200
    assert filtered.content.startswith(b"%PDF")


def test_analytics_requires_authentication(client, seeded):
    for path in ("/api/analytics/dashboard", "/api/analytics",
                 "/api/analytics/report.pdf"):
        assert client.get(path).status_code == 401, path
