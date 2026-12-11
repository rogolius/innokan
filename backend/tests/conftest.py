"""Fixture comune pentru testele API innokan."""
import os
import sys
from pathlib import Path

import pytest

# DB de test separat, înainte de importurile aplicației
TEST_DB = Path(__file__).parent / "test_innokan.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["INNOKAN_SECRET"] = "cheie-de-test-doar-de-test-0123456789"
os.environ["RATE_LIMIT_ENABLED"] = "false"  # dezactivează pentru teste

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
def admin_token(client) -> str:
    res = client.post(
        "/api/auth/login", json={"email": "admin@innokan.ro", "password": "Admin123!"}
    )
    assert res.status_code == 200
    return res.json()["access_token"]


@pytest.fixture(scope="session")
def sm_token(client) -> str:
    res = client.post(
        "/api/auth/login", json={"email": "sm@innokan.ro", "password": "Sm12345!"}
    )
    assert res.status_code == 200
    return res.json()["access_token"]


@pytest.fixture(scope="session")
def dev_token(client) -> str:
    res = client.post(
        "/api/auth/login", json={"email": "dev@innokan.ro", "password": "Dev12345!"}
    )
    assert res.status_code == 200
    return res.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def project_id(client, sm_token) -> int:
    import secrets

    key = f"T{secrets.token_hex(3).upper()}"  # ex. T1A2B3 (max 8 caractere)
    res = client.post(
        "/api/projects",
        json={"name": "Proiect Test", "key": key, "description": " pentru teste"},
        headers=auth(sm_token),
    )
    assert res.status_code == 201
    return res.json()["id"]
