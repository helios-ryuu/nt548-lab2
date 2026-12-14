"""Unit tests for Service A."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_list_users() -> None:
    resp = client.get("/api/users")
    assert resp.status_code == 200
    assert len(resp.json()["users"]) == 4
