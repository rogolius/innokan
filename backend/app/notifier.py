"""Notificări email prin webhook (Resend / SendGrid).

Configurare prin variabile de mediu:
    NOTIFY_PROVIDER   "none" (implicit), "resend" sau "sendgrid"
    NOTIFY_API_KEY    cheia API a providerului
    NOTIFY_FROM_EMAIL adresa expeditorului
"""
import logging

import httpx

from .config import settings

log = logging.getLogger("innokan.notify")

RESEND_URL = "https://api.resend.com/emails"
SENDGRID_URL = "https://api.sendgrid.com/v3/mail/send"


async def _http_post(url: str, headers: dict, payload: dict) -> int:
    async with httpx.AsyncClient(timeout=10) as client:
        res = await client.post(url, headers=headers, json=payload)
        return res.status_code


async def send_email(to: list[str], subject: str, text: str) -> bool:
    """Trimite un email; returnează True dacă a reușit. Nu aruncă niciodată excepții."""
    recipients = [addr for addr in to if addr]
    if not recipients:
        return False

    provider = settings.notify_provider.strip().lower()
    if provider in ("", "none") or not settings.notify_api_key:
        log.info(
            "Notificare email omisă (provider=%r): %s -> %s",
            settings.notify_provider, subject, recipients,
        )
        return False

    try:
        if provider == "resend":
            status = await _http_post(
                RESEND_URL,
                headers={
                    "Authorization": f"Bearer {settings.notify_api_key}",
                    "Content-Type": "application/json",
                },
                payload={
                    "from": settings.notify_from_email,
                    "to": recipients,
                    "subject": subject,
                    "text": text,
                },
            )
        elif provider == "sendgrid":
            status = await _http_post(
                SENDGRID_URL,
                headers={
                    "Authorization": f"Bearer {settings.notify_api_key}",
                    "Content-Type": "application/json",
                },
                payload={
                    "personalizations": [{"to": [{"email": e} for e in recipients]}],
                    "from": {"email": settings.notify_from_email},
                    "subject": subject,
                    "content": [{"type": "text/plain", "value": text}],
                },
            )
        else:
            log.warning("Provider de email necunoscut: %r", provider)
            return False

        ok = 200 <= status < 300
        if not ok:
            log.error("Providerul %s a răspuns %s la: %s", provider, status, subject)
        return ok
    except Exception:
        log.exception("Eroare la trimiterea emailului: %s", subject)
        return False


async def send_test_email(to: list[str]) -> tuple[bool, str]:
    """Trimite un email de test; returnează (success, mesaj)."""
    if not to:
        return False, "Nu există destinatari"
    
    subject = "Test innokan — notificări email"
    text = (
        "Salut,\n\n"
        "Acesta este un email de test de la innokan.\n"
        "Dacă îl primești, configurarea webhook-ului funcționează corect.\n\n"
        "—innokan"
    )
    
    ok = await send_email(to, subject, text)
    if ok:
        return True, f"Email trimis către {', '.join(to)}"
    else:
        return False, "Trimiterea a eșuat (verifică log-urile backend-ului)"
