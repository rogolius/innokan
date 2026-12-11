"""Webhook incoming pentru evenimente externe (ex: GitHub, Jira, Slack)."""
import hashlib
import hmac
import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user, managers
from ..models import Project, Task, User
from ..notifier import send_email

log = logging.getLogger("innokan.webhook")

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


async def verify_signature(payload: bytes, signature: str | None) -> bool:
    """Verifică semnătura HMAC dacă e configurat un secret."""
    if not settings.webhook_secret:
        return True  # fără secret, acceptăm orice
    if not signature:
        return False
    expected = hmac.new(
        settings.webhook_secret.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)


@router.post("/github")
async def github_webhook(
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    x_hub_signature_256: str | None = Header(None),
    x_github_event: str | None = Header(None),
):
    """
    Webhook pentru GitHub: primește evenimente push/pull_request/issues.
    Necesită un secret configurat în GitHub (Settings > Webhooks > Secret).
    """
    body = await request.body()
    
    if not await verify_signature(body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Semnătură invalidă")

    try:
        import json
        payload = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Payload JSON invalid")

    event = x_github_event or payload.get("action", "unknown")
    log.info("Webhook GitHub primit: %s", event)

    # Exemplu: când se face push, trimite o notificare către toți utilizatorii
    if event == "push":
        repo = payload.get("repository", {}).get("name", "necunoscut")
        branch = payload.get("ref", "").replace("refs/heads/", "")
        pusher = payload.get("pusher", {}).get("name", "cineva")
        
        emails = db.query(User.email).all()
        background.add_task(
            send_email,
            [e[0] for e in emails],
            f"[GitHub] Push în {repo}@{branch}",
            f"{pusher} a făcut push în branch-ul {branch} al repo-ului {repo}.\n—innokan",
        )

    return {"status": "received", "event": event}


@router.post("/generic")
async def generic_webhook(
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    x_webhook_secret: str | None = Header(None),
):
    """
    Webhook generic pentru orice serviciu extern care poate trimite JSON + header de secret.
    
    Header opțional: `X-Webhook-Secret: <secret>` (dacă e configurat `WEBHOOK_SECRET`).
    
    Payload așteptat:
    ```json
    {
      "event": "nume_eveniment",
      "message": "mesaj de notificare",
      "recipients": ["email1@example.com", "email2@example.com"]  // opțional
    }
    ```
    """
    body = await request.body()
    
    if settings.webhook_secret:
        if not x_webhook_secret or x_webhook_secret != settings.webhook_secret:
            raise HTTPException(status_code=401, detail="Secret invalid")

    try:
        import json
        payload = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Payload JSON invalid")

    event = payload.get("event", "eveniment")
    message = payload.get("message", "Fără mesaj")
    recipients = payload.get("recipients")

    if not recipients:
        # dacă nu se specifică destinatari, trimite către toți utilizatorii
        recipients = [e[0] for e in db.query(User.email).all()]

    log.info("Webhook generic: %s -> %s", event, recipients)
    background.add_task(
        send_email,
        recipients,
        f"[Webhook] {event}",
        f"{message}\n—innokan",
    )

    return {"status": "queued", "event": event, "recipients": len(recipients)}
