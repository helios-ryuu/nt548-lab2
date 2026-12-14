"""Order Service (Service B) with inter-service summary endpoint."""

import os

import httpx
from fastapi import FastAPI, HTTPException

SERVICE_A_URL = os.getenv("SERVICE_A_URL", "http://service-a:8001")
ORDERS = [
    {"id": 101, "item": "AWS VPC Lab Stack", "status": "deployed"},
    {"id": 102, "item": "FastAPI Microservice", "status": "running"},
]

app = FastAPI(title="NT548 Service B", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "service-b"}


@app.get("/api/orders")
def list_orders() -> dict[str, object]:
    return {"service": "service-b", "orders": ORDERS}


@app.get("/api/summary")
def get_summary() -> dict[str, object]:
    """Fetch users from Service A and combine with local orders."""
    try:
        resp = httpx.get(f"{SERVICE_A_URL}/api/users", timeout=3.0)
        resp.raise_for_status()
        users = resp.json().get("users", [])
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Service A error: {exc}") from exc
    return {"service": "service-b", "users": users, "orders": ORDERS}
