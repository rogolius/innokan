"""Seed cu date demo pentru innokan.

Rulează din directorul backend/:
    .venv/bin/python scripts/seed_demo.py
"""
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.main import run_migrations  # noqa: E402
from app.models import Epic, Label, Project, Sprint, Task, User  # noqa: E402
from app.security import hash_password  # noqa: E402

random = __import__("random")
random.seed(42)


def main() -> None:
    run_migrations()
    db = SessionLocal()

    if db.scalar(select(Project).where(Project.key == "DEMO")):
        print("Seed-ul demo există deja (proiectul DEMO).")
        return

    # Asigură-te că utilizatorii demo există
    demo = {
        "admin@innokan.ro": ("Administrator", "admin", "#ef4444", "Admin123!"),
        "sm@innokan.ro": ("Scrum Master", "scrum_master", "#22c55e", "Sm12345!"),
        "dev@innokan.ro": ("Developer", "developer", "#3b82f6", "Dev12345!"),
    }
    users = {}
    for email, (name, role, color, password) in demo.items():
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email, name=name, role=role, avatar_color=color,
                password_hash=hash_password(password),
            )
            db.add(user)
            db.flush()
        users[role] = user
    db.commit()

    project = Project(
        name="Aplicație Mobilă Innokan",
        key="DEMO",
        description="Lansare MVP aplicație mobilă — demonstrație Scrum complet.",
        wip_in_progress=3,
        wip_review=2,
    )
    db.add(project)
    db.flush()

    admin = db.scalar(select(User).where(User.email == "admin@innokan.ro"))
    sm = users["scrum_master"]
    dev = users["developer"]
    members = [admin, sm, dev]

    epic_auth = Epic(project_id=project.id, name="Autentificare", color="#3b82f6",
                     description="Login, înregistrare, resetare parolă")
    epic_ui = Epic(project_id=project.id, name="Interfață", color="#8b5cf6",
                   description="Ecrane și componente UI")
    epic_api = Epic(project_id=project.id, name="API Backend", color="#22c55e",
                    description="Endpoint-uri și integrări")
    db.add_all([epic_auth, epic_ui, epic_api])

    lbl_bug = Label(project_id=project.id, name="bug", color="#ef4444")
    lbl_feat = Label(project_id=project.id, name="feature", color="#22c55e")
    lbl_tech = Label(project_id=project.id, name="tehnice", color="#64748b")
    db.add_all([lbl_bug, lbl_feat, lbl_tech])
    db.flush()

    today = date.today()
    s1_start = today - timedelta(days=28)
    s2_start = today - timedelta(days=14)
    s3_start = today - timedelta(days=1)

    sprint1 = Sprint(project_id=project.id, name="Sprint 1", goal="Fundamenta: autentificare și schelet API",
                     start_date=s1_start, end_date=s1_start + timedelta(days=13), status="completed")
    sprint2 = Sprint(project_id=project.id, name="Sprint 2", goal="MVP interfață și listare date",
                     start_date=s2_start, end_date=s2_start + timedelta(days=13), status="completed")
    sprint3 = Sprint(project_id=project.id, name="Sprint 3", goal="Polizare și pregătire lansare",
                     start_date=s3_start, end_date=s3_start + timedelta(days=13), status="active")
    db.add_all([sprint1, sprint2, sprint3])
    db.flush()

    def mk(i, title, status, points, sprint, epic, assignee, labels, done_days_ago=None):
        completed_at = None
        if status == "done":
            ago = done_days_ago if done_days_ago is not None else random.randint(1, 10)
            completed_at = datetime.utcnow() - timedelta(days=ago, hours=random.randint(0, 8))
        t = Task(
            project_id=project.id, title=title, status=status,
            position=(i + 1) * 1000.0, story_points=points,
            sprint_id=sprint.id if sprint else None, epic_id=epic.id if epic else None,
            assignee_id=assignee.id if assignee else None,
            due_date=(sprint.end_date if sprint else None),
            completed_at=completed_at,
        )
        t.labels = labels
        return t

    tasks = [
        # Sprint 1 (încheiat): 21p angajate, 18p finalizate
        mk(0, "Tabel utilizatori + migrare", "done", 5, sprint1, epic_api, dev, [lbl_tech], 12),
        mk(1, "Endpoint POST /auth/login", "done", 3, sprint1, epic_auth, dev, [lbl_feat], 10),
        mk(2, "Hash parole bcrypt", "done", 2, sprint1, epic_auth, admin, [lbl_tech], 11),
        mk(3, "Ecran login ( schelet )", "done", 3, sprint1, epic_ui, sm, [lbl_feat], 8),
        mk(4, "Validare formular login", "done", 3, sprint1, epic_ui, sm, [lbl_feat], 6),
        mk(5, "Refresh token", "done", 5, sprint1, epic_auth, dev, [lbl_feat], 3),
        mk(6, "Bug: session expirată fără mesaj", "done", 2, sprint1, epic_auth, dev, [lbl_bug], 2),
        mk(7, "Teste unitare auth", "todo", 3, sprint1, epic_api, dev, [lbl_tech]),
        # Sprint 2 (încheiat): 24p angajate, 21p finalizate
        mk(8, "Listare taskuri (API)", "done", 5, sprint2, epic_api, dev, [lbl_feat], 9),
        mk(9, "Filtrare pe sprint", "done", 3, sprint2, epic_api, dev, [lbl_feat], 7),
        mk(10, "Card task componentă", "done", 5, sprint2, epic_ui, sm, [lbl_feat], 5),
        mk(11, "Drag & drop pe board", "done", 8, sprint2, epic_ui, sm, [lbl_feat], 2),
        mk(12, "Bug: ordinea se inversa", "done", 2, sprint2, epic_ui, dev, [lbl_bug], 1),
        mk(13, "Paginare listă", "todo", 3, sprint2, epic_api, dev, [lbl_tech]),
        # Sprint 3 (activ)
        mk(14, "Burndown chart", "in_progress", 5, sprint3, epic_ui, sm, [lbl_feat]),
        mk(15, "Velocity chart", "todo", 3, sprint3, epic_ui, sm, [lbl_feat]),
        mk(16, "Notificări email", "todo", 8, sprint3, epic_api, dev, [lbl_feat]),
        mk(17, "Export CSV rapoarte", "backlog", 3, None, None, None, []),
        mk(18, "Modul întunecat", "backlog", 5, None, epic_ui, None, [lbl_feat]),
        mk(19, "Migrare la PostgreSQL", "backlog", 8, None, epic_api, None, [lbl_tech]),
        mk(20, "Documentație API OpenAPI", "review", 2, sprint3, epic_api, admin, [lbl_tech]),
    ]
    db.add_all(tasks)
    db.flush()

    # Istoric de evenimente pentru taskurile deja finalizate (calc burndown)
    from app.models import TaskEvent

    for t in tasks:
        db.add(
            TaskEvent(
                task_id=t.id,
                project_id=project.id,
                event_type="created",
                new_status=t.status,
                timestamp=t.created_at or datetime.utcnow(),
            )
        )
        if t.status == "done" and t.completed_at:
            db.add(
                TaskEvent(
                    task_id=t.id,
                    project_id=project.id,
                    event_type="status_changed",
                    old_status="todo",
                    new_status="done",
                    timestamp=t.completed_at,
                )
            )
        if t.sprint_id:
            db.add(
                TaskEvent(
                    task_id=t.id,
                    project_id=project.id,
                    event_type="sprint_changed",
                    new_sprint_id=t.sprint_id,
                    timestamp=t.created_at or datetime.utcnow(),
                )
            )
    db.commit()
    print("Seed demo creat: proiect DEMO cu 3 sprinturi (2 încheiate, 1 activ), 3 epice, 3 etichete, 21 taskuri.")


if __name__ == "__main__":
    main()
