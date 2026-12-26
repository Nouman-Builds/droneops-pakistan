"""Step 9 tests: Quality Center CRUD, metrics math, seed, RBAC (SQE evidence)."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.seed import seed
from app.services.quality_service import seed_quality

ADMIN = ("admin@droneops.pk", "Admin@123")
OPERATOR = ("operator@droneops.pk", "Operator@123")


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    seed()  # demo users/drones + real QA history seed
    return TestClient(app)


def headers(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_seed_is_real_and_idempotent(client):
    m = client.get("/api/quality/metrics", headers=headers(client, *ADMIN)).json()
    # 9 automated suite entries, 6 real register defects, all closed.
    assert m["test_cases"] == {"total": 9, "manual": 0, "automated": 9,
                               "by_status": {"passed": 9, "failed": 0,
                                             "blocked": 0, "not_run": 0}}
    assert m["defects"]["total"] == 6
    assert m["defects"]["by_status"]["closed"] == 6
    assert m["defects"]["closure_rate_percent"] == 100.0
    assert m["defects"]["by_severity"]["critical"] == 2
    assert m["runs"]["pass_rate_percent"] == 100.0
    defects = client.get("/api/quality/defects",
                         headers=headers(client, *ADMIN)).json()
    assert [d["code"] for d in defects] == [f"DEF-00{i}" for i in range(1, 7)]
    assert all(d["root_cause"] and d["fix"] for d in defects)
    # Second seed creates nothing.
    db = SessionLocal()
    try:
        assert seed_quality(db) == {"test_cases": 0, "test_runs": 0, "defects": 0}
    finally:
        db.close()


def test_manual_case_crud_and_pass_rate_math(client):
    h = headers(client, *ADMIN)
    r = client.post("/api/quality/test-cases", headers=h, json={
        "code": "tc-101", "title": "Assign busy drone is rejected",
        "module": "Missions", "requirement_ref": "FR-ASSIGN",
        "preconditions": "D-03 in mission", "steps": "Try to assign D-03",
        "expected_result": "409 with reason", "priority": "critical"})
    assert r.status_code == 201, r.text
    case = r.json()
    assert case["code"] == "TC-101" and case["source"] == "manual"
    assert case["status"] == "not_run"
    # Duplicate code rejected.
    r = client.post("/api/quality/test-cases", headers=h, json={
        "code": "TC-101", "title": "Duplicate"})
    assert r.status_code == 409
    # Update works.
    r = client.patch(f"/api/quality/test-cases/{case['id']}", headers=h,
                     json={"priority": "high"})
    assert r.json()["priority"] == "high"

    # Record 1 pass, 1 fail, 1 blocked on this manual case.
    for status_ in ("passed", "failed", "blocked"):
        r = client.post(f"/api/quality/test-cases/{case['id']}/runs", headers=h,
                        json={"status": status_, "actual_result": f"was {status_}"})
        assert r.status_code == 201, r.text
        assert r.json()["source"] == "manual"
    m = client.get("/api/quality/metrics", headers=h).json()
    # Combined: 9 seeded automated passes + 1 manual pass / 1 fail.
    assert m["runs"]["passed"] == 10 and m["runs"]["failed"] == 1
    assert m["runs"]["blocked"] == 1
    assert m["runs"]["pass_rate_percent"] == round(10 / 11 * 100, 2)
    # Per-source separation is exact.
    assert m["runs_by_source"]["manual"]["pass_rate_percent"] == 50.0
    assert m["runs_by_source"]["automated"]["pass_rate_percent"] == 100.0
    assert m["test_cases"]["manual"] == 1
    # Case status follows latest run; delete blocked by run history.
    cases = client.get("/api/quality/test-cases?source=manual", headers=h).json()
    assert [c["code"] for c in cases] == ["TC-101"]
    assert cases[0]["status"] == "blocked" and cases[0]["run_count"] == 3
    r = client.delete(f"/api/quality/test-cases/{case['id']}", headers=h)
    assert r.status_code == 409


def test_defect_lifecycle_and_closure_rate(client):
    h = headers(client, *ADMIN)
    r = client.post("/api/quality/defects", headers=h, json={
        "code": "DEF-007", "title": "Example defect found in Step 9 testing",
        "severity": "major", "found_in": "Quality Center"})
    assert r.status_code == 201, r.text
    defect = r.json()
    assert defect["status"] == "open" and defect["resolved_at"] is None
    m = client.get("/api/quality/metrics", headers=h).json()
    assert m["defects"]["total"] == 7
    assert m["defects"]["closure_rate_percent"] == round(6 / 7 * 100, 2)
    # open -> fixed sets resolved_at; reopened clears it; closed restores.
    r = client.patch(f"/api/quality/defects/{defect['id']}", headers=h,
                     json={"status": "fixed", "root_cause": "x", "fix": "y"})
    assert r.json()["resolved_at"] is not None
    r = client.patch(f"/api/quality/defects/{defect['id']}", headers=h,
                     json={"status": "reopened"})
    assert r.json()["resolved_at"] is None
    r = client.patch(f"/api/quality/defects/{defect['id']}", headers=h,
                     json={"status": "closed"})
    assert r.json()["status"] == "closed"
    m = client.get("/api/quality/metrics", headers=h).json()
    assert m["defects"]["closure_rate_percent"] == 100.0
    # Filters + duplicate code.
    open_defs = client.get("/api/quality/defects?status=open", headers=h).json()
    assert open_defs == []
    r = client.post("/api/quality/defects", headers=h, json={
        "code": "DEF-007", "title": "Duplicate defect"})
    assert r.status_code == 409


def test_operator_reads_and_records_but_cannot_manage(client):
    h = headers(client, *OPERATOR)
    assert client.get("/api/quality/metrics", headers=h).status_code == 200
    cases = client.get("/api/quality/test-cases?source=automated", headers=h).json()
    assert len(cases) == 9
    # Operator can record a run they executed.
    r = client.post(f"/api/quality/test-cases/{cases[0]['id']}/runs", headers=h,
                    json={"status": "passed", "actual_result": "operator re-check"})
    assert r.status_code == 201, r.text
    assert r.json()["executed_by"] == "Drone Operator"
    # But cannot create/edit test cases or defects.
    assert client.post("/api/quality/test-cases", headers=h, json={
        "code": "TC-999", "title": "Nope"}).status_code == 403
    assert client.post("/api/quality/defects", headers=h, json={
        "code": "DEF-999", "title": "Nope"}).status_code == 403
    assert client.patch(f"/api/quality/test-cases/{cases[0]['id']}",
                        headers=h, json={"priority": "low"}).status_code == 403


def test_unauthenticated_and_validation(client):
    assert client.get("/api/quality/metrics").status_code == 401
    assert client.get("/api/quality/test-cases").status_code == 401
    assert client.get("/api/quality/defects").status_code == 401
    h = headers(client, *ADMIN)
    assert client.get("/api/quality/test-cases?source=bogus",
                      headers=h).status_code == 422
    assert client.post("/api/quality/test-cases", headers=h, json={
        "code": "TC-102", "title": "Bad source", "source": "robot"}
    ).status_code == 422
    assert client.post("/api/quality/test-cases/99999/runs", headers=h,
                       json={"status": "passed"}).status_code == 404
