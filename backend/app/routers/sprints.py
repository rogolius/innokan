from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, managers
from ..models import Project, Sprint, Task, User
from ..notifier import send_email
from ..schemas import SprintCreate, SprintOut, SprintUpdate

router = APIRouter(prefix="/api/projects/{project_id}/sprints", tags=["sprints"])


def sprint_out(db: Session, sprint: Sprint) -> SprintOut:
    out = SprintOut.model_validate(sprint)
    tasks = db.scalars(select(Task).where(Task.sprint_id == sprint.id)).all()
    out.task_count = len(tasks)
    out.total_points = sum(t.story_points or 0 for t in tasks)
    out.completed_points = sum(
        t.story_points or 0 for t in tasks if t.status == "done"
    )
    return out


@router.get("", response_model=list[SprintOut])
def list_sprints(project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    sprints = db.scalars(
        select(Sprint).where(Sprint.project_id == project_id).order_by(Sprint.id.desc())
    ).all()
    return [sprint_out(db, s) for s in sprints]


@router.post("", response_model=SprintOut, status_code=201)
def create_sprint(
    project_id: int,
    body: SprintCreate,
    db: Session = Depends(get_db),
    _: User = Depends(managers),
):
    if db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    if body.start_date and body.end_date and body.end_date < body.start_date:
        raise HTTPException(status_code=422, detail="Data de sfârșit e înainte de data de început")
    sprint = Sprint(project_id=project_id, **body.model_dump())
    db.add(sprint)
    db.commit()
    db.refresh(sprint)
    return sprint_out(db, sprint)


@router.get("/{sprint_id}", response_model=SprintOut)
def get_sprint(project_id: int, sprint_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sprint = db.get(Sprint, sprint_id)
    if sprint is None or sprint.project_id != project_id:
        raise HTTPException(status_code=404, detail="Sprint inexistent")
    return sprint_out(db, sprint)


@router.put("/{sprint_id}", response_model=SprintOut)
def update_sprint(
    project_id: int,
    sprint_id: int,
    body: SprintUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(managers),
):
    sprint = db.get(Sprint, sprint_id)
    if sprint is None or sprint.project_id != project_id:
        raise HTTPException(status_code=404, detail="Sprint inexistent")
    data = body.model_dump(exclude_unset=True)
    start = data.get("start_date", sprint.start_date)
    end = data.get("end_date", sprint.end_date)
    if start and end and end < start:
        raise HTTPException(status_code=422, detail="Data de sfârșit e înainte de data de început")
    for k, v in data.items():
        setattr(sprint, k, v)
    db.commit()
    db.refresh(sprint)
    return sprint_out(db, sprint)


@router.post("/{sprint_id}/start", response_model=SprintOut)
def start_sprint(project_id: int, sprint_id: int, db: Session = Depends(get_db), _: User = Depends(managers)):
    sprint = db.get(Sprint, sprint_id)
    if sprint is None or sprint.project_id != project_id:
        raise HTTPException(status_code=404, detail="Sprint inexistent")
    if sprint.status == "completed":
        raise HTTPException(status_code=400, detail="Sprintul este deja încheiat")
    active = db.scalar(
        select(Sprint).where(
            Sprint.project_id == project_id,
            Sprint.status == "active",
            Sprint.id != sprint.id,
        )
    )
    if active:
        raise HTTPException(status_code=400, detail=f"Există deja un sprint activ: {active.name}")
    sprint.status = "active"
    db.commit()
    db.refresh(sprint)
    return sprint_out(db, sprint)


@router.post("/{sprint_id}/complete", response_model=SprintOut)
def complete_sprint(
    project_id: int,
    sprint_id: int,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    _: User = Depends(managers),
):
    project = db.get(Project, project_id)
    sprint = db.get(Sprint, sprint_id)
    if sprint is None or sprint.project_id != project_id:
        raise HTTPException(status_code=404, detail="Sprint inexistent")
    sprint.status = "completed"
    db.commit()
    db.refresh(sprint)

    # Notifică toți utilizatorii despre încheierea sprintului
    emails = db.scalars(select(User.email)).all()
    out = sprint_out(db, sprint)
    background.add_task(
        send_email,
        emails,
        f"[{project.key}] Sprintul „{sprint.name}” a fost încheiat",
        (
            f"Sprintul „{sprint.name}” din proiectul {project.name} a fost încheiat.\n\n"
            f"Taskuri: {out.task_count}\n"
            f"Puncte finalizate: {out.completed_points}/{out.total_points}\n\n"
            "Vezi rapoartele (burndown și velocity) în innokan.\n—innokan"
        ),
    )
    return out


@router.delete("/{sprint_id}", status_code=204)
def delete_sprint(
    project_id: int,
    sprint_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(managers),
):
    sprint = db.get(Sprint, sprint_id)
    if sprint is None or sprint.project_id != project_id:
        raise HTTPException(status_code=404, detail="Sprint inexistent")
    if sprint.status == "active":
        raise HTTPException(status_code=400, detail="Nu poți șterge un sprint activ")
    db.delete(sprint)
    db.commit()
