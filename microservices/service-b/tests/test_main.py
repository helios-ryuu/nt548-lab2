"""Unit tests for Service B."""

from unittest.mock import MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_list_orders() -> None:
    resp = client.get("/api/orders")
    assert resp.status_code == 200
    assert len(resp.json()["orders"]) == 2


def test_summary_success() -> None:
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"users": [{"id": 1, "name": "Ngo Tien Sy"}]}
    mock_resp.raise_for_status.return_value = None

    with patch("app.main.httpx.get", return_value=mock_resp):
        resp = client.get("/api/summary")

    assert resp.status_code == 200
    assert len(resp.json()["users"]) == 1
    assert len(resp.json()["orders"]) == 2


def test_summary_upstream_error() -> None:
    with patch("app.main.httpx.get", side_effect=httpx.ConnectError("refused")):
        resp = client.get("/api/summary")

    assert resp.status_code == 502
