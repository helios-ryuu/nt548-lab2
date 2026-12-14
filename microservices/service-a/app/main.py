"""User Service (Service A)."""

from fastapi import FastAPI

USERS = [
    {"id": 1, "name": "Ngo Tien Sy", "role": "Tech Lead"},
    {"id": 2, "name": "Tran Hong Phuc", "role": "App Dev"},
    {"id": 3, "name": "Dien Quoc Huy", "role": "QA & Evidence"},
    {"id": 4, "name": "Dang The Long", "role": "Docs & Diagrams"},
]

app = FastAPI(title="NT548 Service A", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "service-a"}


@app.get("/api/users")
def list_users() -> dict[str, object]:
    return {"service": "service-a", "users": USERS}
