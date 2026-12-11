"""Teste pentru WIP limits pe server + istoric de evenimente (task_events)."""
from datetime import date, timedelta

from sqlalchemy import select

from app.models import TaskEvent
from app.database import SessionLocal

from .conftest import auth

TODAY = date.today()


def _db():
    return SessionLocal()


def test_wip_limit_enforced_on_move(client, project_id, sm_token, dev_token):
    """Mutarea peste limita WIP -> 409."""
    # Setează WIP la 1 pentru "În lucru"
    client.put(
        f"/api/projects/{project_id}", json={"wip_in_progress": 1}, headers=auth(sm_token)
    )
    t1 = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "unul", "status": "todo"},
        headers=auth(dev_token),
    ).json()
    t2 = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "doi", "status": "todo"},
        headers=auth(dev_token),
    ).json()

    # Primul mutare merge (0 -> 1)
    res = client.post(
        f"/api/projects/{project_id}/tasks/{t1['id']}/move",
        json={"status": "in_progress", "position": 1000},
        headers=auth(dev_token),
    )
    assert res.status_code == 200

    # Al doilea peste limită (1 -> 2 cu limită 1) -> 409
    res = client.post(
        f"/api/projects/{project_id}/tasks/{t2['id']}/move",
        json={"status": "in_progress", "position": 2000},
        headers=auth(dev_token),
    )
    assert res.status_code == 409
    assert "WIP" in res.json()["detail"]


def test_wip_limit_allows_moving_same_task(client, project_id, sm_token, dev_token):
    """Taskul care își schimbă poziția în aceeași coloană nu e blocat de WIP."""
    client.put(
        f"/api/projects/{project_id}", json={"wip_in_progress": 1}, headers=auth(sm_token)
    )
    t1 = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "singur", "status": "in_progress"},
        headers=auth(dev_token),
    ).json()
    # re-poziționează același task -> OK (exclude_task_id)
    res = client.post(
        f"/api/projects/{project_id}/tasks/{t1['id']}/move",
        json={"status": "in_progress", "position": 5000},
        headers=auth(dev_token),
    )
    assert res.status_code == 200


def test_wip_limit_on_update_status(client, project_id, sm_token, dev_token):
    """Schimbarea statusului prin PUT respectă și ea WIP."""
    client.put(
        f"/api/projects/{project_id}", json={"wip_review": 1}, headers=auth(sm_token)
    )
    t1 = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "a", "status": "todo"},
        headers=auth(dev_token),
    ).json()
    t2 = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "b", "status": "todo"},
        headers=auth(dev_token),
    ).json()
    res = client.put(
        f"/api/projects/{project_id}/tasks/{t1['id']}",
        json={"status": "review"},
        headers=auth(dev_token),
    )
    assert res.status_code == 200
    res = client.put(
        f"/api/projects/{project_id}/tasks/{t2['id']}",
        json={"status": "review"},
        headers=auth(dev_token),
    )
    assert res.status_code == 409


def test_events_recorded_on_status_change(client, project_id, dev_token):
    """Fiecare schimbare de status generează un eveniment în istoric."""
    task = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "cu istoric", "status": "todo"},
        headers=auth(dev_token),
    ).json()
    client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/move",
        json={"status": "in_progress", "position": 1000},
        headers=auth(dev_token),
    )
    client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/move",
        json={"status": "done", "position": 1000},
        headers=auth(dev_token),
    )

    db = _db()
    try:
        events = db.scalars(
            select(TaskEvent).where(TaskEvent.task_id == task["id"]).order_by(TaskEvent.id)
        ).all()
        types = [(e.event_type, e.old_status, e.new_status) for e in events]
        assert ("created", None, "todo") in types
        assert ("status_changed", "todo", "in_progress") in types
        assert ("status_changed", "in_progress", "done") in types
    finally:
        db.close()


def test_burndown_stable_when_task_redone(client, project_id, sm_token, dev_token):
    """Un task scos din done și re-finalizat NU îți distruge istoricul burndown.

    Evenimentul primului "done" rămâne; completed_at rescris nu afectează graficul.
    """
    start = TODAY - timedelta(days=10)
    sprint = client.post(
        f"/api/projects/{project_id}/sprints",
        json={
            "name": "Sprint stabil",
            "start_date": start.isoformat(),
            "end_date": (TODAY + timedelta(days=3)).isoformat(),
        },
        headers=auth(sm_token),
    ).json()
    task = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "flappy", "status": "todo", "story_points": 5, "sprint_id": sprint["id"]},
        headers=auth(dev_token),
    ).json()

    # done -> in_progress -> din nou done (completed_at se rescrie)
    client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/move",
        json={"status": "done", "position": 1000},
        headers=auth(dev_token),
    )
    client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/move",
        json={"status": "in_progress", "position": 1000},
        headers=auth(dev_token),
    )
    client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/move",
        json={"status": "done", "position": 1000},
        headers=auth(dev_token),
    )

    res = client.get(
        f"/api/projects/{project_id}/reports/burndown?sprint_id={sprint['id']}",
        headers=auth(dev_token),
    )
    assert res.status_code == 200
    body = res.json()
    # punctele au fost scăzute o singură dată (primul eveniment done), nu de 2 ori
    assert body["days"][-1]["remaining"] == 0


def test_events_not_created_for_other_projects(client, project_id, sm_token, dev_token, admin_token):
    """Evenimentele din alt proiect nu apar în burndown-ul proiectului curent."""
    # creează un alt proiect cu task done
    other = client.post(
        "/api/projects", json={"name": "Altul", "key": "ALT1"}, headers=auth(sm_token)
    ).json()
    start = TODAY - timedelta(days=5)
    sprint = client.post(
        f"/api/projects/{other['id']}/sprints",
        json={"name": "S", "start_date": start.isoformat(), "end_date": (TODAY + timedelta(days=5)).isoformat()},
        headers=auth(sm_token),
    ).json()
    client.post(
        f"/api/projects/{other['id']}/tasks",
        json={"title": "x", "status": "todo", "story_points": 8, "sprint_id": sprint["id"]},
        headers=auth(dev_token),
    )
    tasks = client.get(f"/api/projects/{other['id']}/tasks", headers=auth(dev_token)).json()
    client.post(
        f"/api/projects/{other['id']}/tasks/{tasks[0]['id']}/move",
        json={"status": "done", "position": 1},
        headers=auth(dev_token),
    )

    # burndown-ul proiectului original nu e influențat
    sprint_orig = client.post(
        f"/api/projects/{project_id}/sprints",
        json={"name": "O", "start_date": start.isoformat(), "end_date": (TODAY + timedelta(days=5)).isoformat()},
        headers=auth(sm_token),
    ).json()
    res = client.get(
        f"/api/projects/{project_id}/reports/burndown?sprint_id={sprint_orig['id']}",
        headers=auth(dev_token),
    )
    assert res.status_code == 200
    assert res.json()["total_points"] == 0
