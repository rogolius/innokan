from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Project, Sprint, Task, User

router = APIRouter(prefix="/api/projects/{project_id}/reports", tags=["reports"])


def get_project_or_404(project_id: int, db: Session) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proiect inexistent")
    return project


@router.get("/burndown")
def burndown(project_id: int, sprint_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    get_project_or_404(project_id, db)
    sprint = db.get(Sprint, sprint_id)
    if sprint is None or sprint.project_id != project_id:
        raise HTTPException(status_code=404, detail="Sprint inexistent")

    tasks = db.scalars(select(Task).where(Task.sprint_id == sprint.id)).all()
    total_points = sum(t.story_points or 0 for t in tasks)

    if not sprint.start_date or not sprint.end_date:
        raise HTTPException(status_code=422, detail="Sprintul nu are date de început/sfârșit")

    today = date.today()
    end = min(sprint.end_date, today) if sprint.status == "active" else sprint.end_date
    days = (end - sprint.start_date).days
    ideal_step = total_points / days if days > 0 else total_points

    done_tasks = [t for t in tasks if t.status == "done" and t.completed_at]
    points_by_date: dict[date, int] = {}
    for t in done_tasks:
        d = t.completed_at.date()
        if sprint.start_date <= d <= sprint.end_date:
            points_by_date[d] = points_by_date.get(d, 0) + (t.story_points or 0)

    data = []
    cumulative = 0
    for i in range(days + 1):
        d = sprint.start_date + timedelta(days=i)
        cumulative += points_by_date.get(d, 0)
        data.append(
            {
                "date": d.isoformat(),
                "remaining": max(total_points - cumulative, 0),
                "ideal": round(total_points - ideal_step * i, 2),
                "actual": (total_points - cumulative) if d <= today or sprint.status == "completed" else None,
            }
        )

    return {
        "sprint": {"id": sprint.id, "name": sprint.name, "status": sprint.status},
        "total_points": total_points,
        "days": data,
    }


@router.get("/velocity")
def velocity(project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    get_project_or_404(project_id, db)
    sprints = db.scalars(
        select(Sprint)
        .where(Sprint.project_id == project_id, Sprint.status == "completed")
        .order_by(Sprint.id)
    ).all()

    data = []
    for sprint in sprints:
        tasks = db.scalars(select(Task).where(Task.sprint_id == sprint.id)).all()
        committed = sum(t.story_points or 0 for t in tasks)
        completed = sum(t.story_points or 0 for t in tasks if t.status == "done")
        data.append(
            {
                "sprint": sprint.name,
                "committed": committed,
                "completed": completed,
            }
        )
    return {"velocity": data}


@router.get("/summary")
def summary(project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    get_project_or_404(project_id, db)
    tasks = db.scalars(select(Task).where(Task.project_id == project_id)).all()
    by_status: dict[str, int] = {}
    for t in tasks:
        by_status[t.status] = by_status.get(t.status, 0) + 1
    active = db.scalars(
        select(Sprint).where(Sprint.project_id == project_id, Sprint.status == "active")
    ).first()
    active_info = None
    if active:
        sprint_tasks = [t for t in tasks if t.sprint_id == active.id]
        active_info = {
            "id": active.id,
            "name": active.name,
            "total_points": sum(t.story_points or 0 for t in sprint_tasks),
            "completed_points": sum(
                t.story_points or 0 for t in sprint_tasks if t.status == "done"
            ),
            "task_count": len(sprint_tasks),
        }
    return {
        "total_tasks": len(tasks),
        "by_status": by_status,
        "total_points": sum(t.story_points or 0 for t in tasks),
        "active_sprint": active_info,
    }
