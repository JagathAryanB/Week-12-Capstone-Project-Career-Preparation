"""Authentication service and initial demo dataset seeding."""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from models.notification import Notification, WebhookIntegration
from models.project import DocumentPage, Project, ProjectMember
from models.task import Task, TaskComment, WorkflowRule
from models.user import User
from utils.security import hash_password


def seed_demo_data(db: Session) -> None:
    """Populate realistic TaskFlow Pro demo workspace when database is empty."""
    if db.query(User).first() is not None:
        return

    today = date.today()
    demo_user = User(
        email="demo@taskflow-pro.example.com",
        username="demo",
        full_name="Aryan Sharma",
        hashed_password=hash_password("DemoPass123!"),
        role="admin",
    )
    teammate = User(
        email="alex@taskflow-pro.example.com",
        username="alex",
        full_name="Alex Rivera",
        hashed_password=hash_password("DemoPass123!"),
        role="member",
    )
    db.add_all([demo_user, teammate])
    db.flush()

    project = Project(
        name="TaskFlow Pro Platform",
        key="TFP",
        description=(
            "Production-ready full-stack project management platform with Kanban boards, "
            "Gantt timeline planning, WebSocket real-time updates, and team analytics."
        ),
        status="active",
        owner_id=demo_user.id,
        start_date=today - timedelta(days=10),
        target_date=today + timedelta(days=18),
    )
    db.add(project)
    db.flush()

    db.add_all(
        [
            ProjectMember(project_id=project.id, user_id=demo_user.id, role="admin"),
            ProjectMember(project_id=project.id, user_id=teammate.id, role="member"),
        ]
    )

    sample_tasks = [
        Task(
            project_id=project.id,
            title="Design PostgreSQL schema & Alembic migrations",
            description="Normalized relational schema for projects, tasks, comments, and analytics.",
            status="done",
            priority="high",
            position=0,
            story_points=5,
            start_date=today - timedelta(days=9),
            due_date=today - timedelta(days=5),
            tags=["backend", "database"],
            assignee_id=demo_user.id,
            reporter_id=demo_user.id,
        ),
        Task(
            project_id=project.id,
            title="Implement JWT & OAuth2 authentication service",
            description="Role-based access control with refresh tokens and bcrypt hashing.",
            status="done",
            priority="urgent",
            position=1,
            story_points=5,
            start_date=today - timedelta(days=7),
            due_date=today - timedelta(days=3),
            tags=["security", "auth"],
            assignee_id=teammate.id,
            reporter_id=demo_user.id,
        ),
        Task(
            project_id=project.id,
            title="Build WebSocket live collaboration engine",
            description="Broadcast Kanban board changes, @mentions, and doc edits in real time.",
            status="review",
            priority="high",
            position=0,
            story_points=8,
            start_date=today - timedelta(days=4),
            due_date=today + timedelta(days=2),
            tags=["realtime", "websocket"],
            assignee_id=demo_user.id,
            reporter_id=demo_user.id,
        ),
        Task(
            project_id=project.id,
            title="Create Gantt chart timeline & burndown analytics",
            description="Interactive Recharts burndown, velocity tracking, and predictive delivery.",
            status="in_progress",
            priority="medium",
            position=0,
            story_points=5,
            start_date=today - timedelta(days=2),
            due_date=today + timedelta(days=5),
            tags=["frontend", "analytics"],
            assignee_id=teammate.id,
            reporter_id=demo_user.id,
        ),
        Task(
            project_id=project.id,
            title="Configure Docker multi-stage build & GitHub Actions CI",
            description="Automated pytest coverage, security scan, and production container builds.",
            status="todo",
            priority="medium",
            position=0,
            story_points=3,
            start_date=today + timedelta(days=1),
            due_date=today + timedelta(days=8),
            tags=["devops", "ci-cd"],
            assignee_id=demo_user.id,
            reporter_id=demo_user.id,
        ),
        Task(
            project_id=project.id,
            title="Add PWA offline manifest & WCAG 2.1 AA audit",
            description="Ensure keyboard navigation, high contrast, and installable PWA mode.",
            status="backlog",
            priority="low",
            position=0,
            story_points=3,
            start_date=today + timedelta(days=4),
            due_date=today + timedelta(days=12),
            tags=["accessibility", "pwa"],
            assignee_id=teammate.id,
            reporter_id=demo_user.id,
        ),
    ]
    db.add_all(sample_tasks)
    db.flush()

    db.add(
        TaskComment(
            task_id=sample_tasks[2].id,
            author_id=teammate.id,
            body="Looks great @demo! Ready for final WebSocket load verification.",
        )
    )
    db.add(
        WorkflowRule(
            project_id=project.id,
            name="Auto-tag completed tasks",
            trigger_status="done",
            action_type="add_tag",
            action_value="shipped",
            is_active=True,
        )
    )
    db.add(
        DocumentPage(
            project_id=project.id,
            title="Architecture & Sprint Decisions",
            content=(
                "# TaskFlow Pro Architecture\n\n"
                "- FastAPI + SQLAlchemy 2.0 + Redis Cache\n"
                "- React 18 + TypeScript + Redux Toolkit + Tailwind CSS\n"
                "- Target: 96%+ test coverage & WCAG 2.1 AA compliance\n"
            ),
            last_edited_by_id=demo_user.id,
        )
    )
    db.add(
        WebhookIntegration(
            project_id=project.id,
            provider="github",
            endpoint_url="https://api.github.com/repos/example/taskflow-pro/dispatches",
            secret_hint="ghp_****demo",
            is_active=True,
        )
    )
    db.add(
        Notification(
            user_id=demo_user.id,
            title="Welcome to TaskFlow Pro",
            message="Your demo workspace is ready with Kanban, Gantt, and real-time analytics.",
            category="info",
            link=f"/projects/{project.id}",
        )
    )
    db.commit()

