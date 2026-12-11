"""Endpoint pentru testarea configurării de notificări email."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, managers
from ..models import User
from ..notifier import send_test_email

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


class TestEmailRequest(BaseModel):
    """Request pentru trimiterea unui email de test."""
    to: list[EmailStr] | None = None  # dacă e None, trimite către utilizatorul curent


class TestEmailResponse(BaseModel):
    success: bool
    message: str


@router.post("/test", response_model=TestEmailResponse)
async def test_notifications(
    body: TestEmailRequest,
    background: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Trimite un email de test către adresa specificată sau către utilizatorul curent.
    
    Necesită autentificare. Utilizatorii normali pot testa doar către ei înșiși;
    admin și scrum master pot testa către oricine.
    """
    if body.to:
        # doar admin/sm pot trimite către alții
        if current_user.role not in ("admin", "scrum_master"):
            raise HTTPException(
                status_code=403,
                detail="Doar admin și scrum master pot trimite teste către alți utilizatori",
            )
        recipients = body.to
    else:
        recipients = [current_user.email]

    success, message = await send_test_email(recipients)
    
    if not success:
        # loghează eroarea dar nu aruncă excepție — răspunsul e 200 cu success=false
        pass
    
    return TestEmailResponse(success=success, message=message)


@router.get("/config")
def get_notification_config(_: User = Depends(managers)):
    """
    Returnează configurarea curentă a notificărilor (fără cheia API).
    Doar admin și scrum master au acces.
    """
    from ..config import settings
    
    return {
        "provider": settings.notify_provider,
        "api_key_configured": bool(settings.notify_api_key),
        "from_email": settings.notify_from_email,
    }
