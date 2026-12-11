from .conftest import auth


def test_list_projects(client, dev_token):
    res = client.get("/api/projects", headers=auth(dev_token))
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_create_project_as_smaster(client, sm_token):
    res = client.post(
        "/api/projects",
        json={"name": "Proiect SM", "key": "SMP", "description": ""},
        headers=auth(sm_token),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["key"] == "SMP"
    assert body["task_count"] == 0


def test_create_project_forbidden_for_developer(client, dev_token):
    res = client.post(
        "/api/projects",
        json={"name": "Interis", "key": "INT"},
        headers=auth(dev_token),
    )
    assert res.status_code == 403


def test_duplicate_key_conflict(client, sm_token):
    first = client.post(
        "/api/projects", json={"name": "Unu", "key": "DUP1"}, headers=auth(sm_token)
    )
    assert first.status_code == 201
    res = client.post(
        "/api/projects", json={"name": "Doi", "key": "DUP1"}, headers=auth(sm_token)
    )
    assert res.status_code == 409


def test_get_project(client, project_id, dev_token):
    res = client.get(f"/api/projects/{project_id}", headers=auth(dev_token))
    assert res.status_code == 200
    assert res.json()["name"] == "Proiect Test"


def test_update_project_wip(client, project_id, sm_token):
    res = client.put(
        f"/api/projects/{project_id}",
        json={"wip_in_progress": 3},
        headers=auth(sm_token),
    )
    assert res.status_code == 200
    assert res.json()["wip_in_progress"] == 3


def test_delete_project_admin_only(client, sm_token, admin_token):
    created = client.post(
        "/api/projects", json={"name": "De șters", "key": "DEL1"}, headers=auth(sm_token)
    ).json()
    res = client.delete(f"/api/projects/{created['id']}", headers=auth(sm_token))
    assert res.status_code == 403
    res = client.delete(f"/api/projects/{created['id']}", headers=auth(admin_token))
    assert res.status_code == 204
