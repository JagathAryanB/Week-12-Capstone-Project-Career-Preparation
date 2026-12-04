"""Ecosystem integrations (GitHub/GitLab, Slack/Teams webhooks) and iCal calendar feed."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from api.deps import get_accessible_project, get_current_user
from models.base import get_db
from models.notification import WebhookIntegration
from models.schemas import IntegrationCreate, IntegrationOut
from models.task import Task
from models.user import User
from services.tasks_worker import dispatch_webhook_event

router = APIRouter(prefix="/api/v1/integrations", tags=["Integrations"])


@router.get("", response_model=List[IntegrationOut])
def list_integrations(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[IntegrationOut]:
    get_accessible_project(db, project_id, current_user)
    items = (
        db.query(WebhookIntegration)
        .filter(WebhookIntegration.project_id == project_id)
        .order_by(WebhookIntegration.created_at.desc())
        .all()
    )
    return [IntegrationOut.model_validate(i) for i in items]


@router.post("", response_model=IntegrationOut, status_code=201)
def create_integration(
    payload: IntegrationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IntegrationOut:
    get_accessible_project(db, payload.project_id, current_user)
    integration = WebhookIntegration(**payload.model_dump())
    db.add(integration)
    db.commit()
    db.refresh(integration)
    return IntegrationOut.model_validate(integration)


@router.delete("/{integration_id}", status_code=204)
def delete_integration(
    integration_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    integration = (
        db.query(WebhookIntegration).filter(WebhookIntegration.id == integration_id).first()
    )
    if integration is None:
        raise HTTPException(status_code=404, detail="Integration not found.")
    get_accessible_project(db, integration.project_id, current_user)
    db.delete(integration)
    db.commit()


@router.post("/{integration_id}/test")
def test_integration(
    integration_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    integration = (
        db.query(WebhookIntegration).filter(WebhookIntegration.id == integration_id).first()
    )
    if integration is None:
        raise HTTPException(status_code=404, detail="Integration not found.")
    get_accessible_project(db, integration.project_id, current_user)
    res = dispatch_webhook_event.delay(
        integration.provider,
        integration.endpoint_url,
        "test_ping",
        f"Test event triggered by {current_user.username}",
    )
    return {"status": "dispatched", "task_id": str(res.id)}


@router.get("/projects/{project_id}/calendar.ics")
def export_calendar_ics(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Generate an iCalendar (.ics) feed for task due dates in the project."""
    project = get_accessible_project(db, project_id, current_user)
    tasks = db.query(Task).filter(Task.project_id == project_id, Task.due_date.isnot(None)).all()

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//TaskFlow Pro//Calendar Sync//EN",
        f"X-WR-CALNAME:{project.name}",
    ]
    for task in tasks:
        dt = task.due_date.strftime("%Y%m%d")
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:taskflow-{project.id}-{task.id}@taskflow-pro.example.com",
                f"DTSTART;VALUE=DATE:{dt}",
                f"DTEND;VALUE=DATE:{dt}",
                f"SUMMARY:[{project.key}] {task.title}",
                f"DESCRIPTION:Priority={task.priority} Status={task.status}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return Response(
        content="\r\n".join(lines),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{project.key.lower()}-calendar.ics"'},
    )

