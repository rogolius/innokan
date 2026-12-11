from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, managers
from ..models import Epic, Project, Task, User
from ..schemas import EpicCreate, EpicOut, EpicUpdate

router = APIRouter(prefix="/api/projects/{project_id}/epics", tags=["epics"])


def get_project_or_404(project_id: int, db: Session) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    return project


def epic_out(db: Session, epic: Epic) -> EpicOut:
    out = EpicOut.model_validate(epic)
    out.task_count = db.scalar(
        select(func.count(Task.id)).where(Task.epic_id == epic.id)
    ) or 0
    out.completed_count = db.scalar(
        select(func.count(Task.id)).where(Task.epic_id == epic.id, Task.status == "done")
    ) or 0
    return out


@router.get("", response_model=list[EpicOut])
def list_epics(project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    get_project_or_404(project_id, db)
    epics = db.scalars(select(Epic).where(Epic.project_id == project_id).order_by(Epic.name)).all()
    return [epic_out(db, e) for e in epics]


@router.post("", response_model=EpicOut, status_code=201)
def create_epic(
    project_id: int,
    body: EpicCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    get_project_or_404(project_id, db)
    epic = Epic(project_id=project_id, **body.model_dump())
    db.add(epic)
    db.commit()
    db.refresh(epic)
    return epic_out(db, epic)


@router.put("/{epic_id}", response_model=EpicOut)
def update_epic(
    project_id: int,
    epic_id: int,
    body: EpicUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    epic = db.get(Epic, epic_id)
    if epic is None or epic.project_id != project_id:
        raise HTTPException(status_code=404, detail="Epic inexistent")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(epic, k, v)
    db.commit()
    db.refresh(epic)
    return epic_out(db, epic)


@router.delete("/{epic_id}", status_code=204)
def delete_epic(
    project_id: int,
    epic_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(managers),
):
    epic = db.get(Epic, epic_id)
    if epic is None or epic.project_id != project_id:
        raise HTTPException(status_code=404, detail="Epic inexistent")
    db.delete(epic)
    db.commit()
