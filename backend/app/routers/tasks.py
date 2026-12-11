import os
import uuid
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import (
    TASK_STATUSES, Attachment, ChecklistItem, Comment, Label, Project, Task, User,
)
from ..notifier import send_email
from ..services.task_service import check_wip_limit, record_task_event
from ..schemas import (
    AttachmentOut, ChecklistItemCreate, ChecklistItemOut, ChecklistItemUpdate,
    CommentCreate, CommentOut, TaskCreate, TaskDetailOut, TaskMove, TaskOut, TaskUpdate,
)

router = APIRouter(prefix="/api/projects/{project_id}/tasks", tags=["tasks"])


def get_project_or_404(project_id: int, db: Session) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    return project


def get_task_or_404(task_id: int, project_id: int, db: Session) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.project_id != project_id:
        raise HTTPException(status_code=404, detail="Task inexistent")
    return task


def task_out(db: Session, task: Task, detail: bool = False) -> TaskOut:
    out = TaskOut.model_validate(task)
    if task.epic:
        out.epic_name = task.epic.name
        out.epic_color = task.epic.color
    if task.sprint:
        out.sprint_name = task.sprint.name
    out.comments_count = len(task.comments)
    out.attachments_count = len(task.attachments)
    out.checklist_total = len(task.checklist)
    out.checklist_done = sum(1 for c in task.checklist if c.done)
    if detail:
        d = TaskDetailOut.model_validate(task)
        d.epic_name = out.epic_name
        d.epic_color = out.epic_color
        d.sprint_name = out.sprint_name
        d.comments_count = out.comments_count
        d.attachments_count = out.attachments_count
        d.checklist_done = out.checklist_done
        d.checklist_total = out.checklist_total
        return d
    return out


@router.get("", response_model=list[TaskOut])
def list_tasks(project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    get_project_or_404(project_id, db)
    tasks = db.scalars(
        select(Task).where(Task.project_id == project_id).order_by(Task.position, Task.id)
    ).all()
    return [task_out(db, t) for t in tasks]


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    project_id: int,
    body: TaskCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project_or_404(project_id, db)
    if body.status not in TASK_STATUSES:
        raise HTTPException(status_code=422, detail="Status invalid")
    check_wip_limit(db, project, body.status)
    data = body.model_dump()
    label_ids = data.pop("label_ids", [])
    max_pos = db.scalar(
        select(func.max(Task.position)).where(
            Task.project_id == project_id, Task.status == data["status"]
        )
    )
    task = Task(project_id=project_id, position=(max_pos or 0) + 1000, **data)
    if label_ids:
        task.labels = db.scalars(select(Label).where(Label.id.in_(label_ids))).all()
    if data["status"] == "done":
        task.completed_at = datetime.utcnow()
    db.add(task)
    db.flush()
    record_task_event(
        db, task, "created", user_id=current_user.id, new_status=task.status
    )
    if task.sprint_id is not None:
        record_task_event(
            db, task, "sprint_changed", user_id=current_user.id, new_sprint_id=task.sprint_id
        )
    db.commit()
    db.refresh(task)
    _notify_assignment(background, db, project, task, actor_id=current_user.id)
    return task_out(db, task)


def _notify_assignment(
    background: BackgroundTasks,
    db: Session,
    project: Project,
    task: Task,
    actor_id: int | None,
) -> None:
    """Trimite email utilizatorului căruia i s-a atribuit taskul (dacă nu cumva e el)."""
    if task.assignee_id is None or task.assignee_id == actor_id:
        return
    assignee = db.get(User, task.assignee_id)
    if assignee is None:
        return
    background.add_task(
        send_email,
        [assignee.email],
        f"[{project.key}] Ți s-a atribuit taskul „{task.title}”",
        (
            f"Salut {assignee.name},\n\n"
            f"Ți-a fost atribuit taskul „{task.title}” (#{task.id}) în proiectul {project.name}.\n"
            f"Status: {task.status}\n"
            + (f"Story points: {task.story_points}\n" if task.story_points else "")
            + (f"Deadline: {task.due_date}\n" if task.due_date else "")
            + "\n—innokan"
        ),
    )


@router.get("/{task_id}", response_model=TaskDetailOut)
def get_task(project_id: int, task_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    task = get_task_or_404(task_id, project_id, db)
    return task_out(db, task, detail=True)


@router.put("/{task_id}", response_model=TaskOut)
def update_task(
    project_id: int,
    task_id: int,
    body: TaskUpdate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project_or_404(project_id, db)
    task = get_task_or_404(task_id, project_id, db)
    data = body.model_dump(exclude_unset=True)
    label_ids = data.pop("label_ids", None)
    old_status = task.status
    old_assignee = task.assignee_id
    old_sprint = task.sprint_id

    new_status = data.get("status", old_status)
    if new_status not in TASK_STATUSES:
        raise HTTPException(status_code=422, detail="Status invalid")
    if new_status != old_status:
        check_wip_limit(db, project, new_status, exclude_task_id=task.id)

    for k, v in data.items():
        setattr(task, k, v)
    if label_ids is not None:
        task.labels = db.scalars(select(Label).where(Label.id.in_(label_ids))).all()
    if task.status == "done" and old_status != "done":
        task.completed_at = datetime.utcnow()
    elif task.status != "done":
        task.completed_at = None

    if task.status != old_status:
        record_task_event(
            db, task, "status_changed",
            user_id=current_user.id, old_status=old_status, new_status=task.status,
        )
    if task.sprint_id != old_sprint:
        record_task_event(
            db, task, "sprint_changed",
            user_id=current_user.id, old_sprint_id=old_sprint, new_sprint_id=task.sprint_id,
        )
    if task.assignee_id != old_assignee:
        record_task_event(
            db, task, "assigned", user_id=current_user.id
        )

    db.commit()
    db.refresh(task)
    if "assignee_id" in data and data["assignee_id"] != old_assignee:
        _notify_assignment(background, db, project, task, actor_id=current_user.id)
    return task_out(db, task)


@router.post("/{task_id}/move", response_model=TaskOut)
def move_task(
    project_id: int,
    task_id: int,
    body: TaskMove,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project_or_404(project_id, db)
    task = get_task_or_404(task_id, project_id, db)
    if body.status not in TASK_STATUSES:
        raise HTTPException(status_code=422, detail="Status invalid")
    old_status = task.status
    old_sprint = task.sprint_id
    check_wip_limit(db, project, body.status, exclude_task_id=task.id)
    task.status = body.status
    task.position = body.position
    if body.sprint_id is not None:
        task.sprint_id = body.sprint_id
    if task.status == "done" and old_status != "done":
        task.completed_at = datetime.utcnow()
    elif task.status != "done":
        task.completed_at = None
    if task.status != old_status:
        record_task_event(
            db, task, "status_changed",
            user_id=current_user.id, old_status=old_status, new_status=task.status,
        )
    if task.sprint_id != old_sprint:
        record_task_event(
            db, task, "sprint_changed",
            user_id=current_user.id, old_sprint_id=old_sprint, new_sprint_id=task.sprint_id,
        )
    db.commit()
    db.refresh(task)
    return task_out(db, task)


@router.delete("/{task_id}", status_code=204)
def delete_task(
    project_id: int,
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, project_id, db)
    db.delete(task)
    db.commit()


# --- Comentarii ----------------------------------------------------------------


@router.get("/{task_id}/comments", response_model=list[CommentOut])
def list_comments(project_id: int, task_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    task = get_task_or_404(task_id, project_id, db)
    return task.comments


@router.post("/{task_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(
    project_id: int,
    task_id: int,
    body: CommentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, project_id, db)
    comment = Comment(task_id=task.id, user_id=user.id, text=body.text)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/{task_id}/comments/{comment_id}", status_code=204)
def delete_comment(
    project_id: int,
    task_id: int,
    comment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_task_or_404(task_id, project_id, db)
    comment = db.get(Comment, comment_id)
    if comment is None or comment.task_id != task_id:
        raise HTTPException(status_code=404, detail="Comentariu inexistent")
    if comment.user_id != user.id and user.role == "developer":
        raise HTTPException(status_code=403, detail="Poți șterge doar comentariile tale")
    db.delete(comment)
    db.commit()


# --- Checklist -----------------------------------------------------------------


@router.get("/{task_id}/checklist", response_model=list[ChecklistItemOut])
def list_checklist(project_id: int, task_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    task = get_task_or_404(task_id, project_id, db)
    return task.checklist


@router.post("/{task_id}/checklist", response_model=ChecklistItemOut, status_code=201)
def add_checklist_item(
    project_id: int,
    task_id: int,
    body: ChecklistItemCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, project_id, db)
    item = ChecklistItem(task_id=task.id, text=body.text)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{task_id}/checklist/{item_id}", response_model=ChecklistItemOut)
def update_checklist_item(
    project_id: int,
    task_id: int,
    item_id: int,
    body: ChecklistItemUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    get_task_or_404(task_id, project_id, db)
    item = db.get(ChecklistItem, item_id)
    if item is None or item.task_id != task_id:
        raise HTTPException(status_code=404, detail="Item inexistent")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{task_id}/checklist/{item_id}", status_code=204)
def delete_checklist_item(
    project_id: int,
    task_id: int,
    item_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    get_task_or_404(task_id, project_id, db)
    item = db.get(ChecklistItem, item_id)
    if item is None or item.task_id != task_id:
        raise HTTPException(status_code=404, detail="Item inexistent")
    db.delete(item)
    db.commit()


# --- atașamente --------------------------------------------------------------------


@router.get("/{task_id}/attachments", response_model=list[AttachmentOut])
def list_attachments(project_id: int, task_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    task = get_task_or_404(task_id, project_id, db)
    return task.attachments


@router.post("/{task_id}/attachments", response_model=AttachmentOut, status_code=201)
async def upload_attachment(
    project_id: int,
    task_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, project_id, db)
    task_dir = os.path.join(settings.upload_dir, str(project_id))
    os.makedirs(task_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}_{os.path.basename(file.filename or 'fisiere')}"
    path = os.path.join(task_dir, stored_name)
    content = await file.read()
    with open(path, "wb") as f:
        f.write(content)
    attachment = Attachment(
        task_id=task.id,
        filename=file.filename or stored_name,
        stored_name=stored_name,
        size=len(content),
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.delete("/{task_id}/attachments/{attachment_id}", status_code=204)
def delete_attachment(
    project_id: int,
    task_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    get_task_or_404(task_id, project_id, db)
    attachment = db.get(Attachment, attachment_id)
    if attachment is None or attachment.task_id != task_id:
        raise HTTPException(status_code=404, detail="Atașament inexistent")
    path = os.path.join(settings.upload_dir, str(project_id), attachment.stored_name)
    if os.path.exists(path):
        os.remove(path)
    db.delete(attachment)
    db.commit()


@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(status_code=404, detail="Atașament inexistent")
    path = os.path.join(settings.upload_dir, str(attachment.task.project_id), attachment.stored_name)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Fișier lipsă pe server")
    return FileResponse(path, filename=attachment.filename)
