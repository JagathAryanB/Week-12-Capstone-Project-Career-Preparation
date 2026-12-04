"""Task CRUD, search/filtering, drag-and-drop move, @mention comments, and file attachments."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from api.deps import get_accessible_project, get_current_user
from models.base import get_db
from models.notification import Notification
from models.schemas import (
    TaskAttachmentOut,
    TaskCommentCreate,
    TaskCommentOut,
    TaskCreate,
    TaskMoveRequest,
    TaskOut,
    TaskUpdate,
)
from models.task import Task, TaskAttachment, TaskComment
from models.user import User
from services.storage_service import resolve_upload_path, save_upload
from services.task_service import (
    apply_workflow_rules,
    invalidate_project_caches,
    notify_mentions,
    record_and_dispatch_event,
)
from services.websocket_manager import ws_manager

router = APIRouter(prefix="/api/v1/tasks", tags=["Tasks"])


@router.get("", response_model=List[TaskOut])
def list_tasks(
    project_id: int,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = None,
    assignee_id: Optional[int] = None,
    search: Optional[str] = None,
    tag: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[TaskOut]:
    """List and filter tasks within an accessible project."""
    get_accessible_project(db, project_id, current_user)
    query = db.query(Task).filter(Task.project_id == project_id)
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority:
        query = query.filter(Task.priority == priority)
    if assignee_id is not None:
        query = query.filter(Task.assignee_id == assignee_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))

    tasks = query.order_by(Task.position.asc(), Task.id.asc()).all()
    if tag:
        tasks = [t for t in tasks if tag in (t.tags or [])]
    return [TaskOut.model_validate(t) for t in tasks]


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    """Create a task, apply matching workflow rules, and notify project WebSocket subscribers."""
    project = get_accessible_project(db, payload.project_id, current_user)
    next_pos = (
        db.query(Task)
        .filter(Task.project_id == payload.project_id, Task.status == payload.status)
        .count()
    )
    task = Task(
        project_id=payload.project_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        position=next_pos,
        story_points=payload.story_points,
        start_date=payload.start_date,
        due_date=payload.due_date,
        assignee_id=payload.assignee_id,
        reporter_id=current_user.id,
        tags=payload.tags,
    )
    db.add(task)
    db.flush()
    apply_workflow_rules(db, task, project)
    mentions = notify_mentions(db, task.description, current_user, project.id, task)
    if task.assignee_id and task.assignee_id != current_user.id:
        db.add(
            Notification(
                user_id=task.assignee_id,
                title="New task assigned",
                message=f"You were assigned '{task.title}'.",
                category="assignment",
                link=f"/projects/{project.id}?task={task.id}",
            )
        )
    record_and_dispatch_event(
        db, project.id, current_user.id, "task_created", f"Task '{task.title}' created"
    )
    db.commit()
    db.refresh(task)
    invalidate_project_caches(project.id)

    out = TaskOut.model_validate(task)
    await ws_manager.broadcast_project(
        project.id, {"event": "task_created", "task": out.model_dump(mode="json")}
    )
    for m in mentions:
        await ws_manager.send_to_user(
            m.user_id, {"event": "notification", "title": m.title, "message": m.message}
        )
    return out


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    get_accessible_project(db, task.project_id, current_user)
    return TaskOut.model_validate(task)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    project = get_accessible_project(db, task.project_id, current_user)

    prev_status = task.status
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)

    if task.status != prev_status:
        apply_workflow_rules(db, task, project)
        record_and_dispatch_event(
            db,
            project.id,
            current_user.id,
            "task_status_changed",
            f"Task '{task.title}' moved from {prev_status} to {task.status}",
        )

    db.commit()
    db.refresh(task)
    invalidate_project_caches(project.id)
    out = TaskOut.model_validate(task)
    await ws_manager.broadcast_project(
        project.id, {"event": "task_updated", "task": out.model_dump(mode="json")}
    )
    return out


@router.post("/{task_id}/move", response_model=TaskOut)
async def move_task(
    task_id: int,
    payload: TaskMoveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    """Move a task across Kanban columns or reorder its position."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    project = get_accessible_project(db, task.project_id, current_user)

    prev_status = task.status
    task.status = payload.status
    task.position = payload.position
    if task.status != prev_status:
        apply_workflow_rules(db, task, project)
        record_and_dispatch_event(
            db,
            project.id,
            current_user.id,
            "task_moved",
            f"Task '{task.title}' moved to {payload.status}",
        )

    db.commit()
    db.refresh(task)
    invalidate_project_caches(project.id)
    out = TaskOut.model_validate(task)
    await ws_manager.broadcast_project(
        project.id, {"event": "task_moved", "task": out.model_dump(mode="json")}
    )
    return out


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    project = get_accessible_project(db, task.project_id, current_user)
    db.delete(task)
    db.commit()
    invalidate_project_caches(project.id)
    await ws_manager.broadcast_project(
        project.id, {"event": "task_deleted", "task_id": task_id}
    )


# --- Comments & @mentions ---
@router.get("/{task_id}/comments", response_model=List[TaskCommentOut])
def list_comments(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[TaskCommentOut]:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    get_accessible_project(db, task.project_id, current_user)

    rows = (
        db.query(TaskComment, User)
        .join(User, TaskComment.author_id == User.id)
        .filter(TaskComment.task_id == task_id)
        .order_by(TaskComment.created_at.asc())
        .all()
    )
    return [
        TaskCommentOut(
            id=c.id,
            task_id=c.task_id,
            author_id=c.author_id,
            author_username=u.username,
            body=c.body,
            created_at=c.created_at,
        )
        for c, u in rows
    ]


@router.post("/{task_id}/comments", response_model=TaskCommentOut, status_code=201)
async def add_comment(
    task_id: int,
    payload: TaskCommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskCommentOut:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    project = get_accessible_project(db, task.project_id, current_user)

    comment = TaskComment(task_id=task_id, author_id=current_user.id, body=payload.body)
    db.add(comment)
    mentions = notify_mentions(db, payload.body, current_user, project.id, task)
    db.commit()
    db.refresh(comment)

    out = TaskCommentOut(
        id=comment.id,
        task_id=comment.task_id,
        author_id=comment.author_id,
        author_username=current_user.username,
        body=comment.body,
        created_at=comment.created_at,
    )
    await ws_manager.broadcast_project(
        project.id, {"event": "comment_added", "comment": out.model_dump(mode="json")}
    )
    for m in mentions:
        await ws_manager.send_to_user(
            m.user_id, {"event": "notification", "title": m.title, "message": m.message}
        )
    return out


# --- File Attachments ---
@router.get("/{task_id}/attachments", response_model=List[TaskAttachmentOut])
def list_attachments(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[TaskAttachmentOut]:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    get_accessible_project(db, task.project_id, current_user)
    items = (
        db.query(TaskAttachment)
        .filter(TaskAttachment.task_id == task_id)
        .order_by(TaskAttachment.created_at.desc())
        .all()
    )
    return [TaskAttachmentOut.model_validate(a) for a in items]


@router.post("/{task_id}/attachments", response_model=TaskAttachmentOut, status_code=201)
async def upload_attachment(
    task_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskAttachmentOut:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    get_accessible_project(db, task.project_id, current_user)

    stored_name, content_type, size_bytes = await save_upload(file)
    attachment = TaskAttachment(
        task_id=task_id,
        uploaded_by_id=current_user.id,
        original_filename=file.filename or stored_name,
        stored_filename=stored_name,
        content_type=content_type,
        size_bytes=size_bytes,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return TaskAttachmentOut.model_validate(attachment)


@router.get("/{task_id}/attachments/{attachment_id}/download")
def download_attachment(
    task_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    get_accessible_project(db, task.project_id, current_user)

    attachment = (
        db.query(TaskAttachment)
        .filter(TaskAttachment.id == attachment_id, TaskAttachment.task_id == task_id)
        .first()
    )
    if attachment is None:
        raise HTTPException(status_code=404, detail="Attachment not found.")
    file_path = resolve_upload_path(attachment.stored_filename)
    return FileResponse(
        path=file_path,
        media_type=attachment.content_type,
        filename=attachment.original_filename,
    )

