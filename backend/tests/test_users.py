from .conftest import auth


def test_create_user_as_admin(client, admin_token):
    res = client.post(
        "/api/users",
        json={"email": "nou@innokan.ro", "name": "Utilizator Nou", "password": "ParolaNoua123!", "role": "developer"},
        headers=auth(admin_token),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "nou@innokan.ro"
    assert body["role"] == "developer"
    return body


def test_create_user_forbidden_for_dev(client, dev_token):
    res = client.post(
        "/api/users",
        json={"email": "incercat@innokan.ro", "name": "X", "password": "parola123"},
        headers=auth(dev_token),
    )
    assert res.status_code == 403


def test_duplicate_email(client, admin_token):
    res = client.post(
        "/api/users",
        json={"email": "admin@innokan.ro", "name": "X", "password": "parola123"},
        headers=auth(admin_token),
    )
    assert res.status_code == 409


def test_change_role_and_login(client, admin_token, sm_token):
    created = client.post(
        "/api/users",
        json={"email": "promovat@innokan.ro", "name": "Promovat", "password": "ParolaSlaba123!", "role": "developer"},
        headers=auth(admin_token),
    ).json()
    res = client.put(
        f"/api/users/{created['id']}", json={"role": "scrum_master"}, headers=auth(admin_token)
    )
    assert res.status_code == 200
    assert res.json()["role"] == "scrum_master"

    login = client.post(
        "/api/auth/login", json={"email": "promovat@innokan.ro", "password": "ParolaSlaba123!"}
    )
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "scrum_master"


def test_cannot_delete_self(client, admin_token):
    me = client.get("/api/auth/me", headers=auth(admin_token)).json()
    res = client.delete(f"/api/users/{me['id']}", headers=auth(admin_token))
    assert res.status_code == 400


def test_delete_user(client, admin_token):
    created = client.post(
        "/api/users",
        json={"email": "de-sters@innokan.ro", "name": "De șters", "password": "ParolaSlaba123!"},
        headers=auth(admin_token),
    ).json()
    res = client.delete(f"/api/users/{created['id']}", headers=auth(admin_token))
    assert res.status_code == 204
