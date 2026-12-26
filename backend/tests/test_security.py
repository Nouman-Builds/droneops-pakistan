"""Step 10 security tests: authentication, RBAC, injection safety (SQE)."""
import os
import time

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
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

# One representative protected endpoint per module.
PROTECTED = [
    ("GET", "/api/auth/me"),
    ("GET", "/api/users"),
    ("GET", "/api/drones"),
    ("GET", "/api/missions"),
    ("GET", "/api/missions/1/waypoints"),
    ("POST", "/api/missions/1/plan"),
    ("POST", "/api/missions/1/recommendations"),
    ("GET", "/api/scenarios"),
    ("GET", "/api/missions/1/simulation"),
    ("GET", "/api/analytics/dashboard"),
    ("GET", "/api/analytics"),
    ("GET", "/api/analytics/report.pdf"),
    ("GET", "/api/quality/metrics"),
    ("GET", "/api/quality/test-cases"),
    ("GET", "/api/quality/defects"),
]


def call(client, method, path, **kw):
    return client.request(method, path, **kw)


def test_no_token_401_every_module(client):
    for method, path in PROTECTED:
        r = call(client, method, path, json={} if method == "POST" else None)
        assert r.status_code == 401, (method, path, r.status_code)


def test_garbage_and_tampered_token_401(client):
    for token in ("garbage", "a.b.c", "", "Bearer", "x" * 200):
        r = client.get("/api/drones",
                       headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401, token[:20]
    # A real token with one character flipped must not verify.
    good = headers(client, *ADMIN)["Authorization"].split()[1]
    flipped = good[:-1] + ("A" if good[-1] != "A" else "B")
    r = client.get("/api/drones", headers={"Authorization": f"Bearer {flipped}"})
    assert r.status_code == 401


def test_expired_token_401(client):
    # Mint a correctly-signed token whose expiry is already in the past
    # by temporarily back-dating time during creation.
    real_time = time.time
    try:
        time.time = lambda: real_time() - 10 * 24 * 3600  # 10 days ago
        stale = create_access_token(subject="1", role="admin")
    finally:
        time.time = real_time
    r = client.get("/api/drones", headers={"Authorization": f"Bearer {stale}"})
    assert r.status_code == 401, r.text


def test_operator_forbidden_writes(client):
    h = headers(client, *OPERATOR)
    assert client.post("/api/drones", headers=h,
                       json={"code": "D-SEC1", "name": "Nope"}).status_code == 403
    assert client.post("/api/missions", headers=h, json={
        "title": "Nope Mission", "category": "flood_assessment"}).status_code == 403
    assert client.post("/api/scenarios", headers=h, json={
        "title": "Nope Scenario"}).status_code == 403
    assert client.post("/api/quality/test-cases", headers=h, json={
        "code": "TC-SEC", "title": "Nope", "module": "Security"}).status_code == 403
    assert client.post("/api/quality/defects", headers=h, json={
        "code": "DEF-SEC", "title": "Nope", "severity": "minor"}).status_code == 403
    # ...but reading is allowed everywhere.
    for path in ("/api/drones", "/api/missions", "/api/scenarios",
                 "/api/analytics/dashboard", "/api/quality/metrics"):
        assert client.get(path, headers=h).status_code == 200, path


def test_planner_cannot_manage_users(client):
    h = headers(client, *PLANNER)
    assert client.get("/api/users", headers=h).status_code == 403
    assert client.post("/api/users", headers=h, json={
        "email": "evil@droneops.pk", "name": "Evil",
        "password": "EvilPass@123", "role": "admin"}).status_code == 403
    # Planner CAN see the directory (needed to assign operators).
    assert client.get("/api/users/directory", headers=h).status_code == 200


def test_wrong_password_and_unknown_user_401(client):
    for email, password in (("admin@droneops.pk", "Wrong@123"),
                            ("admin@droneops.pk", ""),
                            ("nobody@droneops.pk", "Admin@123")):
        r = client.post("/api/auth/login",
                        json={"email": email, "password": password})
        assert r.status_code in (401, 422), (email, r.status_code)
        assert "access_token" not in r.text


INJECTIONS = [
    "' OR '1'='1",
    "admin@droneops.pk' --",
    "' OR 1=1; DROP TABLE users; --",
    "\" OR \"\"=\"",
    "%' UNION SELECT * FROM users --",
]


def test_sql_injection_login_no_bypass(client):
    for payload in INJECTIONS:
        r = client.post("/api/auth/login",
                        json={"email": payload, "password": payload})
        assert r.status_code in (401, 422), (payload, r.status_code)
        assert "access_token" not in r.text
        r = client.post("/api/auth/login",
                        json={"email": "admin@droneops.pk", "password": payload})
        assert r.status_code == 401, payload
    # Users table still intact: real login still works afterwards.
    assert headers(client, *ADMIN)


def test_sql_injection_search_treated_as_text(client):
    h = headers(client, *ADMIN)
    for payload in INJECTIONS:
        for path in (f"/api/drones?search={payload}",
                     f"/api/missions?search={payload}"):
            r = client.get(path, headers=h)
            assert r.status_code == 200, (path, r.status_code)
            assert isinstance(r.json(), list)
    # Fleet still there after the DROP TABLE attempt.
    assert client.get("/api/drones", headers=h).json()
