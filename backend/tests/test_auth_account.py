"""Account tests."""
import os, re
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_droneops.db")
import pytest
from fastapi.testclient import TestClient
from app.db.session import Base, engine
from app.main import app
from app.seed import seed
from app.services import email_service

sent = []

@pytest.fixture(scope="module")
def client(monkeypatch_module=None):
    Base.metadata.drop_all(bind=engine)
    seed()
    return TestClient(app)

@pytest.fixture(autouse=True)
def capture_email(monkeypatch):
    sent.clear()
    monkeypatch.setattr(email_service, "send_email", lambda to, subject, body: sent.append((to, body)) or True)

def test_register_creates_operator_and_logs_in(client):
    r = client.post("/api/auth/register", json={"name": "Test User", "email": "test.user@example.com", "password": "Password@123"})
    assert r.status_code == 201, r.text
    assert r.json()["user"]["role"] == "operator"
    assert r.json()["access_token"]
    dup = client.post("/api/auth/register", json={"name": "Test User", "email": "test.user@example.com", "password": "Password@123"})
    assert dup.status_code == 409

def test_forgot_and_reset_with_emailed_code(client):
    r = client.post("/api/auth/forgot-password", json={"email": "test.user@example.com"})
    assert r.status_code == 200
    assert len(sent) == 1 and sent[0][0] == "test.user@example.com"
    code = re.search(r"\b(\d{6})\b", sent[0][1]).group(1)
    bad = client.post("/api/auth/reset-password", json={"email": "test.user@example.com", "code": "000000" if code != "000000" else "111111", "new_password": "NewPass@123"})
    assert bad.status_code == 400
    ok = client.post("/api/auth/reset-password", json={"email": "test.user@example.com", "code": code, "new_password": "NewPass@123"})
    assert ok.status_code == 200, ok.text
    assert client.post("/api/auth/login", json={"email": "test.user@example.com", "password": "Password@123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "test.user@example.com", "password": "NewPass@123"}).status_code == 200
    reuse = client.post("/api/auth/reset-password", json={"email": "test.user@example.com", "code": code, "new_password": "Other@12345"})
    assert reuse.status_code == 400

def test_dummy_accounts_get_no_reset_email(client):
    for email in ("planner@droneops.pk", "operator@droneops.pk", "nobody@example.com"):
        r = client.post("/api/auth/forgot-password", json={"email": email})
        assert r.status_code == 200
    assert sent == []
