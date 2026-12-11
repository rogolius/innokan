"""Logica de business pentru taskuri: WIP limits + înregistrare evenimente.

Routerele rămân subțiri; regulile de aici sunt testabile fără HTTP.
"""
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Task, TaskEvent, User

# Coloanele cu limită WIP configurabilă pe proiect
WIP_FIELD_BY_STATUS = {
    "todo": "wip_todo",
    "in_progress": "wip_in_progress",
    "review": "wip_review",
}

WIP_LABEL_BY_STATUS = {
    "todo": "De făcut",
    "in_progress": "În lucru",
    "review": "Revizuire",
}


def check_wip_limit(
    db: Session,
    project,
    status: str,
    exclude_task_id: int | None = None,
) -> None:
    """Verifică limita WIP pentru coloana `status`; 409 dacă e depășită.

    `exclude_task_id` exclude taskul curent (la mutarea lui însuși).
    """
    field = WIP_FIELD_BY_STATUS.get(status)
    if field is None:
        return
    limit = getattr(project, field, None)
    if limit is None:
        return

    query = select(func.count(Task.id)).where(
        Task.project_id == project.id, Task.status == status
    )
    if exclude_task_id is not None:
        query = query.where(Task.id != exclude_task_id)
    count = db.scalar(query) or 0

    if count >= limit:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Limita WIP pentru „{WIP_LABEL_BY_STATUS[status]}” este {limit} "
                f"taskuri (actual: {count}). Mută un task înainte de a adăuga altul."
            ),
        )


def record_task_event(
    db: Session,
    task: Task,
    event_type: str,
    *,
    user_id: int | None = None,
    old_status: str | None = None,
    new_status: str | None = None,
    old_sprint_id: int | None = None,
    new_sprint_id: int | None = None,
) -> TaskEvent:
    """Adaugă un eveniment în istoricul append-only (fără commit — caller-ul face commit)."""
    event = TaskEvent(
        task_id=task.id,
        project_id=task.project_id,
        event_type=event_type,
        old_status=old_status,
        new_status=new_status,
        old_sprint_id=old_sprint_id,
        new_sprint_id=new_sprint_id,
        user_id=user_id,
    )
    db.add(event)
    db.flush()
    return event
