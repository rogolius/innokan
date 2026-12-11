from datetime import date, timedelta

from .conftest import auth

TODAY = date.today()


def _make_completed_sprint(client, project_id, sm_token, dev_token, name, days_ago_start):
    start = TODAY - timedelta(days=days_ago_start)
    end = start + timedelta(days=13)
    sprint = client.post(
        f"/api/projects/{project_id}/sprints",
        json={
            "name": name,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers=auth(sm_token),
    ).json()
    client.post(
        f"/api/projects/{project_id}/sprints/{sprint['id']}/start", headers=auth(sm_token)
    )
    task = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": f"task {name}", "status": "todo", "story_points": 8, "sprint_id": sprint["id"]},
        headers=auth(dev_token),
    ).json()
    client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "ramás", "status": "todo", "story_points": 2, "sprint_id": sprint["id"]},
        headers=auth(dev_token),
    )
    client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/move",
        json={"status": "done", "position": 1},
        headers=auth(dev_token),
    )
    client.post(
        f"/api/projects/{project_id}/sprints/{sprint['id']}/complete", headers=auth(sm_token)
    )
    return sprint


def test_burndown_structure(client, project_id, sm_token, dev_token):
    # sprint început acum 10 zile, se încheie în 3 zile -> finalizările de azi contează
    sprint = _make_completed_sprint(client, project_id, sm_token, dev_token, "Sprint BD", 10)
    res = client.get(
        f"/api/projects/{project_id}/reports/burndown?sprint_id={sprint['id']}",
        headers=auth(dev_token),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total_points"] == 10
    assert len(body["days"]) == 14
    assert body["days"][0]["remaining"] == 10
    assert body["days"][-1]["remaining"] == 2  # doar taskul "ramás" rămâne


def test_burndown_missing_dates(client, project_id, sm_token, dev_token):
    sprint = client.post(
        f"/api/projects/{project_id}/sprints",
        json={"name": "fără date"},
        headers=auth(sm_token),
    ).json()
    res = client.get(
        f"/api/projects/{project_id}/reports/burndown?sprint_id={sprint['id']}",
        headers=auth(dev_token),
    )
    assert res.status_code == 422


def test_velocity(client, project_id, sm_token, dev_token):
    _make_completed_sprint(client, project_id, sm_token, dev_token, "Sprint V1", 30)
    _make_completed_sprint(client, project_id, sm_token, dev_token, "Sprint V2", 16)
    res = client.get(
        f"/api/projects/{project_id}/reports/velocity", headers=auth(dev_token)
    )
    assert res.status_code == 200
    velocity = res.json()["velocity"]
    assert len(velocity) >= 2
    entry = next(v for v in velocity if v["sprint"] == "Sprint V2")
    assert entry["committed"] == 10
    assert entry["completed"] == 8


def test_summary(client, project_id, dev_token):
    client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "t1", "status": "todo", "story_points": 3},
        headers=auth(dev_token),
    )
    client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "t2", "status": "done", "story_points": 2},
        headers=auth(dev_token),
    )
    res = client.get(f"/api/projects/{project_id}/reports/summary", headers=auth(dev_token))
    assert res.status_code == 200
    body = res.json()
    assert body["total_tasks"] == 2
    assert body["total_points"] == 5
    assert body["by_status"]["todo"] == 1
    assert body["by_status"]["done"] == 1
