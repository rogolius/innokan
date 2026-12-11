from .conftest import auth


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["app"] == "innokan"


def test_login_valid(client):
    res = client.post(
        "/api/auth/login", json={"email": "admin@innokan.ro", "password": "Admin123!"}
    )
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "admin"
    assert "password_hash" not in body["user"]


def test_login_wrong_password(client):
    res = client.post(
        "/api/auth/login", json={"email": "admin@innokan.ro", "password": "greșită"}
    )
    assert res.status_code == 401


def test_login_unknown_user(client):
    res = client.post(
        "/api/auth/login", json={"email": "nicio@innokan.ro", "password": "x123456"}
    )
    assert res.status_code == 401


def test_me_without_token(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_me_with_token(client, dev_token):
    res = client.get("/api/auth/me", headers=auth(dev_token))
    assert res.status_code == 200
    assert res.json()["role"] == "developer"


def test_me_invalid_token(client):
    res = client.get("/api/auth/me", headers=auth("token-fals"))
    assert res.status_code == 401
