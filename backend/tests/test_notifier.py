from .conftest import auth

"""Teste pentru modulul de notificări email (webhook)."""
import pytest

from app import notifier


@pytest.fixture
def no_provider(monkeypatch):
    monkeypatch.setattr(notifier.settings, "notify_provider", "none")
    monkeypatch.setattr(notifier.settings, "notify_api_key", "")


@pytest.fixture
def resend_provider(monkeypatch):
    monkeypatch.setattr(notifier.settings, "notify_provider", "resend")
    monkeypatch.setattr(notifier.settings, "notify_api_key", "re_test_key")
    monkeypatch.setattr(notifier.settings, "notify_from_email", "test@innokan.ro")


@pytest.mark.anyio
async def test_skip_fara_provider(no_provider):
    assert await notifier.send_email(["a@b.c"], "subiect", "text") is False


@pytest.mark.anyio
async def test_skip_fara_cheie(monkeypatch):
    monkeypatch.setattr(notifier.settings, "notify_provider", "resend")
    monkeypatch.setattr(notifier.settings, "notify_api_key", "")
    assert await notifier.send_email(["a@b.c"], "subiect", "text") is False


@pytest.mark.anyio
async def test_liste_golite(no_provider):
    assert await notifier.send_email([], "subiect", "text") is False


@pytest.mark.anyio
async def test_trimitere_resend_reusita(resend_provider, monkeypatch):
    captured = {}

    async def fake_post(url, headers, payload):
        captured["url"] = url
        captured["headers"] = headers
        captured["payload"] = payload
        return 200

    monkeypatch.setattr(notifier, "_http_post", fake_post)
    ok = await notifier.send_email(["dev@innokan.ro"], "Salut", "Conținut")
    assert ok is True
    assert captured["url"] == notifier.RESEND_URL
    assert captured["headers"]["Authorization"] == "Bearer re_test_key"
    assert captured["payload"]["to"] == ["dev@innokan.ro"]
    assert captured["payload"]["subject"] == "Salut"


@pytest.mark.anyio
async def test_provider_sendgrid(resend_provider, monkeypatch):
    monkeypatch.setattr(notifier.settings, "notify_provider", "sendgrid")
    captured = {}

    async def fake_post(url, headers, payload):
        captured["url"] = url
        captured["payload"] = payload
        return 202

    monkeypatch.setattr(notifier, "_http_post", fake_post)
    ok = await notifier.send_email(["a@b.c", "d@e.f"], "Subiect", "Text")
    assert ok is True
    assert captured["url"] == notifier.SENDGRID_URL
    assert captured["payload"]["personalizations"][0]["to"] == [
        {"email": "a@b.c"},
        {"email": "d@e.f"},
    ]


@pytest.mark.anyio
async def test_erori_nu_arunca_exceptii(resend_provider, monkeypatch):
    async def boom(url, headers, payload):
        raise ConnectionError("network down")

    monkeypatch.setattr(notifier, "_http_post", boom)
    assert await notifier.send_email(["a@b.c"], "s", "t") is False


@pytest.mark.anyio
async def test_provider_necunoscut(monkeypatch):
    monkeypatch.setattr(notifier.settings, "notify_provider", "smtp-mistakes")
    monkeypatch.setattr(notifier.settings, "notify_api_key", "x")
    assert await notifier.send_email(["a@b.c"], "s", "t") is False


def test_atribuire_task_nu_strica_api_fara_provider(client, project_id, sm_token, dev_token):
    """Cu provider='none' (implicit), notificarea e omisă dar task-ul se creează normal."""
    users = client.get("/api/users", headers=auth(dev_token)).json()
    dev = next(u for u in users if u["role"] == "developer")
    res = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"title": "cu responsabil", "status": "todo", "assignee_id": dev["id"]},
        headers=auth(sm_token),
    )
    assert res.status_code == 201
    assert res.json()["assignee_id"] == dev["id"]

    # schimbarea responsabilului tot nu trebuie să strice răspunsul
    res = client.put(
        f"/api/projects/{project_id}/tasks/{res.json()['id']}",
        json={"assignee_id": None},
        headers=auth(sm_token),
    )
    assert res.status_code == 200
    assert res.json()["assignee_id"] is None
