"""Task CRUD, @mention notifications, workflow automation, and caching invalidation."""

import re
from typing import List, Optional

from sqlalchemy.orm import Session

from models.notification import ActivityLog, Notification, WebhookIntegration
from models.project import Project
from models.task import Task, WorkflowRule
from models.user import User
from services.tasks_worker import dispatch_webhook_event
from utils.cache import cache_manager

MENTION_PATTERN = re.compile(r"@([a-zA-Z0-9_.-]+)")


def invalidate_project_caches(project_id: int) -> None:
    """Clear analytics and task list caches for a project."""
    cache_manager.delete_prefix(f"analytics:project:{project_id}")
    cache_manager.delete_prefix(f"tasks:project:{project_id}")


def apply_workflow_rules(db: Session, task: Task, project: Project) -> List[str]:
    """Execute active workflow rules matching the task's current status."""
    triggered: List[str] = []
    rules = (
        db.query(WorkflowRule)
        .filter(
            WorkflowRule.project_id == project.id,
            WorkflowRule.trigger_status == task.status,
            WorkflowRule.is_active.is_(True),
        )
        .all()
    )
    for rule in rules:
        if rule.action_type == "add_tag" and rule.action_value:
            tags = list(task.tags or [])
            if rule.action_value not in tags:
                tags.append(rule.action_value)
                task.tags = tags
                triggered.append(rule.name)
        elif rule.action_type == "set_priority" and rule.action_value in {
            "low",
            "medium",
            "high",
            "urgent",
        }:
            task.priority = rule.action_value
            triggered.append(rule.name)
        elif rule.action_type == "notify_owner":
            db.add(
                Notification(
                    user_id=project.owner_id,
                    title=f"Workflow: {rule.name}",
                    message=f"Task '{task.title}' moved to '{task.status}'.",
                    category="workflow",
                    link=f"/projects/{project.id}",
                )
            )
            triggered.append(rule.name)
    return triggered


def notify_mentions(
    db: Session,
    text: str,
    author: User,
    project_id: int,
    task: Task,
) -> List[Notification]:
    """Create notifications for valid @username mentions inside comments or descriptions."""
    usernames = set(MENTION_PATTERN.findall(text or ""))
    if not usernames:
        return []

    created: List[Notification] = []
    mentioned_users = db.query(User).filter(User.username.in_(usernames)).all()
    for user in mentioned_users:
        if user.id == author.id:
            continue
        notif = Notification(
            user_id=user.id,
            title=f"@{author.username} mentioned you",
            message=f"In task '{task.title}': {text[:140]}",
            category="mention",
            link=f"/projects/{project_id}?task={task.id}",
        )
        db.add(notif)
        created.append(notif)
    return created


def record_and_dispatch_event(
    db: Session,
    project_id: int,
    actor_id: Optional[int],
    event_type: str,
    summary: str,
) -> None:
    """Record an audit activity entry and trigger active project webhook integrations."""
    db.add(
        ActivityLog(
            project_id=project_id,
            actor_id=actor_id,
            event_type=event_type,
            summary=summary[:255],
        )
    )
    integrations = (
        db.query(WebhookIntegration)
        .filter(
            WebhookIntegration.project_id == project_id,
            WebhookIntegration.is_active.is_(True),
        )
        .all()
    )
    for hook in integrations:
        dispatch_webhook_event.delay(hook.provider, hook.endpoint_url, event_type, summary)

