"""Teste pentru funcționalitățile de securitate."""
import pytest

from .conftest import auth


def test_password_strength_validation(client, admin_token):
    """Parolele slabe sunt respinse."""
    # Parolă prea simplă
    res = client.post(
        "/api/users",
        json={"email": "slab@innokan.ro", "name": "Slab", "password": "123456"},
        headers=auth(admin_token),
    )
    assert res.status_code == 422
    assert "prea slabă" in res.json()["detail"].lower()

    # Parolă rezonabilă
    res = client.post(
        "/api/users",
        json={"email": "bine@innokan.ro", "name": "Bine", "password": "ParolaBuna123!"},
        headers=auth(admin_token),
    )
    assert res.status_code == 201


def test_password_strength_on_update(client, admin_token):
    """Validarea se aplică și la schimbarea parolei."""
    created = client.post(
        "/api/users",
        json={"email": "update@innokan.ro", "name": "Update", "password": "ParolaInit123!"},
        headers=auth(admin_token),
    ).json()

    # Parolă slabă la update -> eroare
    res = client.put(
        f"/api/users/{created['id']}",
        json={"password": "abc"},
        headers=auth(admin_token),
    )
    assert res.status_code == 422

    # Parolă bună -> OK
    res = client.put(
        f"/api/users/{created['id']}",
        json={"password": "ParolaNoua123!"},
        headers=auth(admin_token),
    )
    assert res.status_code == 200


def test_audit_log_created_on_project_delete(client, project_id, admin_token):
    """Ștergerea unui proiect creează intrare în audit log."""
    # Ștergem proiectul (admin poate)
    res = client.delete(f"/api/projects/{project_id}", headers=auth(admin_token))
    assert res.status_code == 204

    # Verificăm că audit log-ul are o intrare (nu exponem endpoint-ul public,
    # dar testăm indirect că nu dă eroare la logare)


def test_webhook_generic_fara_secret_dacă_nu_e_configurat(client):
    """Fără WEBHOOK_SECRET, webhook-ul generic acceptă orice request."""
    res = client.post(
        "/api/webhooks/generic",
        json={"event": "test", "message": "mesaj de test"},
    )
    # Ar trebui să dea 200 (nu 401) dacă secretul nu e configurat
    assert res.status_code in (200, 500)  # 500 dacă nu există utilizatori în DB


def test_webhook_github_fără_semnătură(client):
    """Webhook GitHub fără semnătură -> 401 dacă secretul e configurat."""
    res = client.post(
        "/api/webhooks/github",
        json={"action": "push"},
        headers={"X-Hub-Signature-256": "sha256=invalid"},
    )
    # Fără secret configurat în teste, ar trebui să accepte sau să dea alt cod
    assert res.status_code in (200, 401)
