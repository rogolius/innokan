from datetime import date, timedelta

from .conftest import auth

TODAY = date.today()


def _sprint_payload(name, **overrides):
    body = {
        "name": name,
        "goal": "obiectiv de test",
        "start_date": TODAY.isoformat(),
        "end_date": (TODAY + timedelta(days=13)).isoformat(),
    }
    body.update(overrides)
    return body


def test_create_sprint(client, project_id, sm_token):
    res = client.post(
        f"/api/projects/{project_id}/sprints",
        json=_sprint_payload("Sprint T1"),
        headers=auth(sm_token),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "planning"
    assert body["total_points"] == 0


def test_sprint_invalid_dates(client, project_id, sm_token):
    res = client.post(
        f"/api/projects/{project_id}/sprints",
        json=_sprint_payload(
            "Sprint rău",
            start_date=TODAY.isoformat(),
            end_date=(TODAY - timedelta(days=1)).isoformat(),
        ),
        headers=auth(sm_token),
    )
    assert res.status_code == 422


def test_sprint_lifecycle(client, project_id, sm_token):
    sprint = client.post(
        f"/api/projects/{project_id}/sprints",
        json=_sprint_payload("Sprint ciclu"),
        headers=auth(sm_token),
    ).json()

    res = client.post(
        f"/api/projects/{project_id}/sprints/{sprint['id']}/start", headers=auth(sm_token)
    )
    assert res.status_code == 200
    assert res.json()["status"] == "active"

    # al doilea sprint activ -> eroare
    sprint2 = client.post(
        f"/api/projects/{project_id}/sprints",
        json=_sprint_payload("Sprint doi"),
        headers=auth(sm_token),
    ).json()
    res = client.post(
        f"/api/projects/{project_id}/sprints/{sprint2['id']}/start", headers=auth(sm_token)
    )
    assert res.status_code == 400

    # ștergere sprint activ -> eroare
    res = client.delete(
        f"/api/projects/{project_id}/sprints/{sprint['id']}", headers=auth(sm_token)
    )
    assert res.status_code == 400

    res = client.post(
        f"/api/projects/{project_id}/sprints/{sprint['id']}/complete", headers=auth(sm_token)
    )
    assert res.json()["status"] == "completed"


def test_task_points_rollup_in_sprint(client, project_id, sm_token, dev_token):
    sprint = client.post(
        f"/api/projects/{project_id}/sprints",
        json=_sprint_payload("Sprint puncte"),
        headers=auth(sm_token),
    ).json()
    t1 = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "cu puncte", "status": "todo", "story_points": 5, "sprint_id": sprint["id"]},
        headers=auth(dev_token),
    ).json()
    client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "fără puncte", "status": "todo", "sprint_id": sprint["id"]},
        headers=auth(dev_token),
    )
    res = client.get(
        f"/api/projects/{project_id}/sprints/{sprint['id']}", headers=auth(sm_token)
    )
    body = res.json()
    assert body["task_count"] == 2
    assert body["total_points"] == 5
    assert body["completed_points"] == 0

    client.post(
        f"/api/projects/{project_id}/tasks/{t1['id']}/move",
        json={"status": "done", "position": 1},
        headers=auth(dev_token),
    )
    res = client.get(
        f"/api/projects/{project_id}/sprints/{sprint['id']}", headers=auth(sm_token)
    )
    assert res.json()["completed_points"] == 5
