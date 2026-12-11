from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# --- Users -----------------------------------------------------------------


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    role: str
    avatar_color: str


class UserCreate(BaseModel):
    email: EmailStr
    name: str
    password: str = Field(min_length=6)
    role: str = "developer"


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    password: Optional[str] = Field(default=None, min_length=6)


# --- Auth ------------------------------------------------------------------


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# --- Projects --------------------------------------------------------------


class ProjectBase(BaseModel):
    name: str
    key: str = Field(min_length=2, max_length=8)
    description: str = ""


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    key: Optional[str] = None
    description: Optional[str] = None
    wip_todo: Optional[int | None] = None
    wip_in_progress: Optional[int | None] = None
    wip_review: Optional[int | None] = None


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    wip_todo: Optional[int] = None
    wip_in_progress: Optional[int] = None
    wip_review: Optional[int] = None
    created_at: datetime

    task_count: int = 0
    active_sprint: Optional["SprintOut"] = None


# --- Sprints ----------------------------------------------------------------


class SprintBase(BaseModel):
    name: str
    goal: str = ""
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class SprintCreate(SprintBase):
    pass


class SprintUpdate(BaseModel):
    name: Optional[str] = None
    goal: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[str] = None


class SprintOut(SprintBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    status: str
    created_at: datetime

    task_count: int = 0
    total_points: int = 0
    completed_points: int = 0


# --- Epics ------------------------------------------------------------------


class EpicBase(BaseModel):
    name: str
    color: str = "#8b5cf6"
    description: str = ""


class EpicCreate(EpicBase):
    pass


class EpicUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None


class EpicOut(EpicBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    task_count: int = 0
    completed_count: int = 0


# --- Labels ------------------------------------------------------------------


class LabelBase(BaseModel):
    name: str
    color: str = "#64748b"


class LabelCreate(LabelBase):
    pass


class LabelOut(LabelBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int


# --- Comments / Checklist / Attachments --------------------------------------


class CommentCreate(BaseModel):
    text: str = Field(min_length=1)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    created_at: datetime
    user: UserOut


class ChecklistItemCreate(BaseModel):
    text: str = Field(min_length=1)


class ChecklistItemUpdate(BaseModel):
    text: Optional[str] = None
    done: Optional[bool] = None


class ChecklistItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    done: bool


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    size: int
    uploaded_at: datetime


# --- Tasks --------------------------------------------------------------------


class TaskBase(BaseModel):
    title: str = Field(min_length=1)
    description: str = ""
    status: str = "backlog"
    story_points: Optional[int] = Field(default=None, ge=0)
    sprint_id: Optional[int] = None
    epic_id: Optional[int] = None
    assignee_id: Optional[int] = None
    due_date: Optional[date] = None
    label_ids: list[int] = []


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    story_points: Optional[int | None] = Field(default=None, ge=0)
    sprint_id: Optional[int | None] = None
    epic_id: Optional[int | None] = None
    assignee_id: Optional[int | None] = None
    due_date: Optional[date | None] = None
    label_ids: Optional[list[int]] = None


class TaskMove(BaseModel):
    status: str
    position: float
    sprint_id: Optional[int | None] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str
    status: str
    position: float
    story_points: Optional[int]
    due_date: Optional[date]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]
    sprint_id: Optional[int]
    epic_id: Optional[int]
    assignee_id: Optional[int]
    labels: list[LabelOut] = []
    assignee: Optional[UserOut] = None
    epic_name: Optional[str] = None
    epic_color: Optional[str] = None
    sprint_name: Optional[str] = None
    comments_count: int = 0
    attachments_count: int = 0
    checklist_done: int = 0
    checklist_total: int = 0


class TaskDetailOut(TaskOut):
    comments: list[CommentOut] = []
    checklist: list[ChecklistItemOut] = []
    attachments: list[AttachmentOut] = []


ProjectOut.model_rebuild()
SprintOut.model_rebuild()
