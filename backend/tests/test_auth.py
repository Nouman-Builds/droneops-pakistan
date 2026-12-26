"""Step 1 tests: authentication + RBAC (SQE evidence)."""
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


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_admin_login_and_me(client):
    r = login(client, "admin@droneops.pk", "Admin@123")
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert r.json()["user"]["role"] == "admin"
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "admin@droneops.pk"


def test_wrong_password_rejected(client):
    assert login(client, "admin@droneops.pk", "wrong-password").status_code == 401


def test_unauthenticated_rejected(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/users").status_code == 401


def test_operator_cannot_manage_users(client):
    token = login(client, "operator@droneops.pk", "Operator@123").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/users", headers=headers).status_code == 403
    r = client.post("/api/users", headers=headers, json={
        "name": "New Person", "email": "new@droneops.pk",
        "password": "Password@123", "role": "operator"})
    assert r.status_code == 403


def test_admin_creates_user_and_duplicate_email_conflicts(client):
    token = login(client, "admin@droneops.pk", "Admin@123").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"name": "Ayesha Khan", "email": "ayesha@droneops.pk",
               "password": "Password@123", "role": "planner"}
    assert client.post("/api/users", headers=headers, json=payload).status_code == 201
    assert client.post("/api/users", headers=headers, json=payload).status_code == 409
    # New user can actually log in with the created credentials.
    assert login(client, "ayesha@droneops.pk", "Password@123").status_code == 200


def test_short_password_validation(client):
    token = login(client, "admin@droneops.pk", "Admin@123").json()["access_token"]
    r = client.post("/api/users", headers={"Authorization": f"Bearer {token}"}, json={
        "name": "Short Pass", "email": "short@droneops.pk", "password": "123", "role": "operator"})
    assert r.status_code == 422
