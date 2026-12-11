import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, SessionLocal, engine
from .models import User
from .security import hash_password
from .routers import auth, users, projects, sprints, epics, labels, tasks, reports


def seed(db: Session) -> None:
    if db.scalar(select(User).limit(1)):
        return
    demo_users = [
        ("admin@innokan.ro", "Administrator", "admin", "Admin123!"),
        ("sm@innokan.ro", "Scrum Master", "scrum_master", "Sm12345!"),
        ("dev@innokan.ro", "Developer", "developer", "Dev12345!"),
    ]
    colors = ["#ef4444", "#22c55e", "#3b82f6"]
    for i, (email, name, role, password) in enumerate(demo_users):
        db.add(
            User(
                email=email,
                name=name,
                role=role,
                password_hash=hash_password(password),
                avatar_color=colors[i],
            )
        )
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    os.makedirs(settings.upload_dir, exist_ok=True)
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(sprints.router)
app.include_router(epics.router)
app.include_router(labels.router)
app.include_router(tasks.router)
app.include_router(reports.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}
