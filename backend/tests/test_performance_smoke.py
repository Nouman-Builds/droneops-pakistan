"""Step 10 performance smoke tests (SQE).

Not a load test: a sanity bound proving the read-heavy endpoints stay
responsive with a fleet/mission volume far beyond demo data. Bounds are
deliberately generous (<2s) so the test is stable on student laptops;
actual timings are printed for the evidence record.
"""
import os
import time

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.models.core import Drone, DroneStatus, Mission, MissionStatus, Waypoint
from app.seed import seed

BOUND_SECONDS = 2.0


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    seed()
    db = SessionLocal()
    try:
        for i in range(50):
            db.add(Drone(code=f"D-PERF{i:02d}", name=f"Perf Drone {i}",
                         model="PerfX", battery_percent=50 + (i % 50),
                         battery_health=90, max_flight_minutes=45,
                         payload_capacity_kg=3,
                         status=DroneStatus.AVAILABLE, is_active=True))
        db.flush()
        for i in range(50):
            m = Mission(title=f"Perf Mission {i}",
                        category="flood_assessment",
                        status=MissionStatus.CREATED if i % 2
                        else MissionStatus.COMPLETED,
                        speed_kmh=45, battery_reserve_percent=20)
            db.add(m)
            db.flush()
            db.add(Waypoint(mission_id=m.id, sequence=1, name="Base",
                            latitude=31.5204, longitude=74.3587))
            db.add(Waypoint(mission_id=m.id, sequence=2, name="River",
                            latitude=31.5404, longitude=74.3787))
        db.commit()
    finally:
        db.close()
    return TestClient(app)


def headers(client):
    r = client.post("/api/auth/login", json={
        "email": "planner@droneops.pk", "password": "Planner@123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def timed(label, fn):
    start = time.perf_counter()
    response = fn()
    elapsed = time.perf_counter() - start
    print(f"PERF {label}: {elapsed * 1000:.1f} ms "
          f"(status {response.status_code}, bound {BOUND_SECONDS}s)")
    assert response.status_code == 200, response.text
    assert elapsed < BOUND_SECONDS, f"{label} took {elapsed:.2f}s"
    return response


def test_dashboard_and_analytics_with_50_drones_50_missions(client):
    h = headers(client)
    dash = timed("GET /api/analytics/dashboard",
                 lambda: client.get("/api/analytics/dashboard", headers=h))
    assert dash.json()["fleet"]["total_drones"] >= 50
    timed("GET /api/analytics",
          lambda: client.get("/api/analytics", headers=h))
    timed("GET /api/drones (list)",
          lambda: client.get("/api/drones", headers=h))
    timed("GET /api/missions (list)",
          lambda: client.get("/api/missions", headers=h))


def test_recommendation_with_50_drones(client):
    h = headers(client)
    missions = client.get("/api/missions", headers=h).json()
    target = next(m for m in missions if m["waypoint_count"] >= 2)
    rec = timed("POST recommendations (50+ drones)",
                lambda: client.post(
                    f"/api/missions/{target['id']}/recommendations",
                    headers=h, json={}))
    assert len(rec.json()["candidates"]) >= 50
