from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Label, Project, User
from ..schemas import LabelCreate, LabelOut

router = APIRouter(prefix="/api/projects/{project_id}/labels", tags=["labels"])


@router.get("", response_model=list[LabelOut])
def list_labels(project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    return db.scalars(select(Label).where(Label.project_id == project_id).order_by(Label.name)).all()


@router.post("", response_model=LabelOut, status_code=201)
def create_label(
    project_id: int,
    body: LabelCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    label = Label(project_id=project_id, **body.model_dump())
    db.add(label)
    db.commit()
    db.refresh(label)
    return label


@router.delete("/{label_id}", status_code=204)
def delete_label(
    project_id: int,
    label_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    label = db.get(Label, label_id)
    if label is None or label.project_id != project_id:
        raise HTTPException(status_code=404, detail="Etichetă inexistentă")
    db.delete(label)
    db.commit()
