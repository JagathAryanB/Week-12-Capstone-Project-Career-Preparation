"""Pydantic v2 schemas for API request validation and response serialization."""

from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

TaskStatus = Literal["backlog", "todo", "in_progress", "review", "done"]
TaskPriority = Literal["low", "medium", "high", "urgent"]
UserRole = Literal["admin", "manager", "member"]
IntegrationProvider = Literal["github", "gitlab", "slack", "teams", "calendar"]


# --- Auth & User ---
class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    username_or_email: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class OAuthLoginRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    oauth_subject: Optional[str] = None


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str
    role: str
    avatar_url: Optional[str] = None
    oauth_provider: Optional[str] = None
    is_active: bool
    created_at: datetime


class AuthTokens(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Projects & Docs ---
class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    key: str = Field(min_length=2, max_length=16, pattern=r"^[A-Z0-9]+$")
    description: str = ""
    start_date: Optional[date] = None
    target_date: Optional[date] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    description: Optional[str] = None
    status: Optional[Literal["active", "archived", "completed"]] = None
    start_date: Optional[date] = None
    target_date: Optional[date] = None


class ProjectMemberAdd(BaseModel):
    username_or_email: str
    role: UserRole = "member"


class ProjectMemberOut(BaseModel):
    user_id: int
    username: str
    full_name: str
    email: str
    role: str


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    key: str
    description: str
    status: str
    owner_id: int
    start_date: Optional[date] = None
    target_date: Optional[date] = None
    created_at: datetime
    updated_at: datetime


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = ""


class DocumentUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    content: Optional[str] = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    content: str
    last_edited_by_id: Optional[int] = None
    updated_at: datetime


# --- Tasks, Comments, Attachments, Workflows ---
class TaskCreate(BaseModel):
    project_id: int
    title: str = Field(min_length=2, max_length=240)
    description: str = ""
    status: TaskStatus = "todo"
    priority: TaskPriority = "medium"
    story_points: int = Field(default=3, ge=1, le=21)
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    assignee_id: Optional[int] = None
    tags: List[str] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=240)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    position: Optional[int] = Field(default=None, ge=0)
    story_points: Optional[int] = Field(default=None, ge=1, le=21)
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    assignee_id: Optional[int] = None
    tags: Optional[List[str]] = None


class TaskMoveRequest(BaseModel):
    status: TaskStatus
    position: int = Field(ge=0)


class TaskAttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    original_filename: str
    content_type: str
    size_bytes: int
    created_at: datetime


class TaskCommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


class TaskCommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    author_id: int
    author_username: str = ""
    body: str
    created_at: datetime


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str
    status: str
    priority: str
    position: int
    story_points: int
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    tags: List[str]
    assignee_id: Optional[int] = None
    reporter_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class WorkflowRuleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    trigger_status: TaskStatus
    action_type: Literal["add_tag", "set_priority", "notify_owner"]
    action_value: str = Field(default="", max_length=255)


class WorkflowRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    name: str
    trigger_status: str
    action_type: str
    action_value: str
    is_active: bool


# --- Notifications & Integrations ---
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    category: str
    link: Optional[str] = None
    is_read: bool
    created_at: datetime


class IntegrationCreate(BaseModel):
    project_id: int
    provider: IntegrationProvider
    endpoint_url: str = Field(min_length=5, max_length=512)
    secret_hint: str = ""


class IntegrationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    provider: str
    endpoint_url: str
    secret_hint: str
    is_active: bool
    created_at: datetime


# --- Analytics ---
class BurndownPoint(BaseModel):
    day: str
    ideal_remaining: float
    actual_remaining: float


class VelocityPoint(BaseModel):
    sprint: str
    committed_points: int
    completed_points: int


class ProjectAnalyticsOut(BaseModel):
    project_id: int
    total_tasks: int
    completed_tasks: int
    completion_rate: float
    total_story_points: int
    completed_story_points: int
    predicted_completion_date: Optional[str] = None
    avg_cycle_days: float
    burndown: List[BurndownPoint]
    velocity: List[VelocityPoint]
    status_breakdown: dict[str, int]
    priority_breakdown: dict[str, int]

