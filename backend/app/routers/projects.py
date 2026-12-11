from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..audit import log_action
from ..database import get_db
from ..deps import get_current_user, managers, require_roles
from ..models import Project, Sprint, Task, User
from ..schemas import ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter(prefix="/api/projects", tags=["projects"])


def project_out(db: Session, project: Project) -> ProjectOut:
    out = ProjectOut.model_validate(project)
    out.task_count = db.scalar(
        select(func.count(Task.id)).where(Task.project_id == project.id)
    ) or 0
    active = db.scalar(
        select(Sprint)
        .where(Sprint.project_id == project.id, Sprint.status == "active")
        .order_by(Sprint.id.desc())
    )
    if active:
        from .sprints import sprint_out

        out.active_sprint = sprint_out(db, active)
    return out


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    projects = db.scalars(select(Project).order_by(Project.name)).all()
    return [project_out(db, p) for p in projects]


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    body: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(managers),
):
    if db.scalar(select(Project).where(Project.key == body.key.upper())):
        raise HTTPException(status_code=409, detail="Cheia proiectului există deja")
    project = Project(name=body.name, key=body.key.upper(), description=body.description)
    db.add(project)
    db.commit()
    db.refresh(project)
    log_action(
        db,
        user_id=current_user.id,
        action="create_project",
        resource_type="project",
        resource_id=project.id,
        details={"name": project.name, "key": project.key},
    )
    return project_out(db, project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    return project_out(db, project)


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    body: ProjectUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(managers),
):
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    data = body.model_dump(exclude_unset=True)
    if "key" in data and data["key"]:
        data["key"] = data["key"].upper()
    for k, v in data.items():
        setattr(project, k, v)
    db.commit()
    db.refresh(project)
    return project_out(db, project)


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    
    # Loghează înainte de ștergere
    log_action(
        db,
        user_id=current_user.id,
        action="delete_project",
        resource_type="project",
        resource_id=project.id,
        details={"name": project.name, "key": project.key},
    )
    
    db.delete(project)
    db.commit()
