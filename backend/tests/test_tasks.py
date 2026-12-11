from datetime import date

from .conftest import auth


def _create_task(client, project_id, token, **overrides):
    body = {"title": "Task de test", "status": "todo", "story_points": 3}
    body.update(overrides)
    res = client.post(f"/api/projects/{project_id}/tasks", json=body, headers=auth(token))
    assert res.status_code == 201
    return res.json()


def test_create_and_list_tasks(client, project_id, dev_token):
    task = _create_task(client, project_id, dev_token)
    assert task["status"] == "todo"
    res = client.get(f"/api/projects/{project_id}/tasks", headers=auth(dev_token))
    assert res.status_code == 200
    assert any(t["id"] == task["id"] for t in res.json())


def test_create_task_invalid_status(client, project_id, dev_token):
    res = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "X", "status": "inexistenta"},
        headers=auth(dev_token),
    )
    assert res.status_code == 422


def test_update_task_done_sets_completed_at(client, project_id, dev_token):
    task = _create_task(client, project_id, dev_token)
    res = client.put(
        f"/api/projects/{project_id}/tasks/{task['id']}",
        json={"status": "done"},
        headers=auth(dev_token),
    )
    assert res.status_code == 200
    assert res.json()["completed_at"] is not None
    # reluat -> completed_at curățat
    res = client.put(
        f"/api/projects/{project_id}/tasks/{task['id']}",
        json={"status": "in_progress"},
        headers=auth(dev_token),
    )
    assert res.json()["completed_at"] is None


def test_move_task(client, project_id, dev_token):
    task = _create_task(client, project_id, dev_token)
    res = client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/move",
        json={"status": "in_progress", "position": 2000},
        headers=auth(dev_token),
    )
    assert res.status_code == 200
    assert res.json()["status"] == "in_progress"
    assert res.json()["position"] == 2000


def test_task_labels_and_counts(client, project_id, sm_token):
    label = client.post(
        f"/api/projects/{project_id}/labels",
        json={"name": "bug", "color": "#ef4444"},
        headers=auth(sm_token),
    ).json()
    task = _create_task(client, project_id, sm_token, label_ids=[label["id"]])
    assert [l["id"] for l in task["labels"]] == [label["id"]]
    assert task["comments_count"] == 0
    assert task["checklist_total"] == 0


def test_comments_crud(client, project_id, dev_token):
    task = _create_task(client, project_id, dev_token)
    res = client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/comments",
        json={"text": "Primul comentariu"},
        headers=auth(dev_token),
    )
    assert res.status_code == 201
    comment_id = res.json()["id"]
    res = client.get(
        f"/api/projects/{project_id}/tasks/{task['id']}/comments", headers=auth(dev_token)
    )
    assert len(res.json()) == 1
    res = client.delete(
        f"/api/projects/{project_id}/tasks/{task['id']}/comments/{comment_id}",
        headers=auth(dev_token),
    )
    assert res.status_code == 204


def test_checklist_crud(client, project_id, dev_token):
    task = _create_task(client, project_id, dev_token)
    client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/checklist",
        json={"text": "pas 1"},
        headers=auth(dev_token),
    )
    items = client.get(
        f"/api/projects/{project_id}/tasks/{task['id']}/checklist", headers=auth(dev_token)
    ).json()
    assert len(items) == 1
    client.put(
        f"/api/projects/{project_id}/tasks/{task['id']}/checklist/{items[0]['id']}",
        json={"done": True},
        headers=auth(dev_token),
    )
    detail = client.get(
        f"/api/projects/{project_id}/tasks/{task['id']}", headers=auth(dev_token)
    ).json()
    assert detail["checklist_done"] == 1
    assert detail["checklist_total"] == 1


def test_attachment_upload_and_delete(client, project_id, dev_token):
    task = _create_task(client, project_id, dev_token)
    res = client.post(
        f"/api/projects/{project_id}/tasks/{task['id']}/attachments",
        files={"file": ("nota.txt", b"continut de test", "text/plain")},
        headers=auth(dev_token),
    )
    assert res.status_code == 201
    att = res.json()
    assert att["filename"] == "nota.txt"
    assert att["size"] == len(b"continut de test")

    res = client.get(
        f"/api/projects/{project_id}/tasks/attachments/{att['id']}/download",
        headers=auth(dev_token),
    )
    assert res.status_code == 200
    assert res.content == b"continut de test"

    res = client.delete(
        f"/api/projects/{project_id}/tasks/{task['id']}/attachments/{att['id']}",
        headers=auth(dev_token),
    )
    assert res.status_code == 204


def test_delete_task(client, project_id, dev_token):
    task = _create_task(client, project_id, dev_token)
    res = client.delete(
        f"/api/projects/{project_id}/tasks/{task['id']}", headers=auth(dev_token)
    )
    assert res.status_code == 204
    res = client.get(f"/api/projects/{project_id}/tasks/{task['id']}", headers=auth(dev_token))
    assert res.status_code == 404
