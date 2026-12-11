"""Utilitare pentru audit logging."""
import json
from datetime import datetime

from sqlalchemy.orm import Session

from .models import AuditLog


def log_action(
    db: Session,
    user_id: int | None,
    action: str,
    resource_type: str,
    resource_id: int | None = None,
    details: dict | None = None,
) -> None:
    """
    Loghează o acțiune în audit log.
    
    Args:
        db: sesiunea DB
        user_id: ID-ul utilizatorului care a făcut acțiunea (None pentru anonimi)
        action: tipul acțiunii (ex: "create_project", "delete_task")
        resource_type: tipul resursei (ex: "project", "task", "user")
        resource_id: ID-ul resursei (opțional)
        details: dicționar cu detalii suplimentare (serializat ca JSON)
    """
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        timestamp=datetime.utcnow(),
        details=json.dumps(details or {}, ensure_ascii=False),
    )
    db.add(entry)
    db.commit()
