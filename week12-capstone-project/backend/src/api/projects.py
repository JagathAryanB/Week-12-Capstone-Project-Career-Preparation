"""Project CRUD, team membership, collaborative docs, workflow rules, and CSV/PDF export endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from api.deps import get_accessible_project, get_current_user
from models.base import get_db
from models.notification import ActivityLog
from models.project import DocumentPage, Project, ProjectMember
from models.schemas import (
    DocumentCreate,
    DocumentOut,
    DocumentUpdate,
    ProjectCreate,
    ProjectMemberAdd,
    ProjectMemberOut,
    ProjectOut,
    ProjectUpdate,
    WorkflowRuleCreate,
    WorkflowRuleOut,
)
from models.task import Task, WorkflowRule
from models.user import User
from services.export_service import export_tasks_csv, export_tasks_pdf
from services.task_service import invalidate_project_caches, record_and_dispatch_event
from services.websocket_manager import ws_manager

router = APIRouter(prefix="/api/v1/projects", tags=["Projects"])


@router.get("", response_model=List[ProjectOut])
def list_projects(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> List[ProjectOut]:
    """List projects accessible to the authenticated user."""
    if current_user.role == "admin":
        projects = db.query(Project).order_by(Project.created_at.desc()).all()
    else:
        member_project_ids = select(ProjectMember.project_id).where(
            ProjectMember.user_id == current_user.id
        )
        projects = (
            db.query(Project)
            .filter(
                or_(
                    Project.owner_id == current_user.id,
                    Project.id.in_(member_project_ids),
                )
            )
            .order_by(Project.created_at.desc())
            .all()
        )
    return [ProjectOut.model_validate(p) for p in projects]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Create a new project and enroll the creator as project admin."""
    if db.query(Project).filter(Project.key == payload.key).first() is not None:
        raise HTTPException(status_code=409, detail="Project key already exists.")

    project = Project(
        name=payload.name,
        key=payload.key,
        description=payload.description,
        owner_id=current_user.id,
        start_date=payload.start_date,
        target_date=payload.target_date,
    )
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=current_user.id, role="admin"))
    record_and_dispatch_event(
        db, project.id, current_user.id, "project_created", f"Project {project.name} created"
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Get a single project by ID."""
    project = get_accessible_project(db, project_id, current_user)
    return ProjectOut.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Update project metadata or dates."""
    project = get_accessible_project(db, project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    invalidate_project_caches(project_id)
    return ProjectOut.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a project (owner or system admin only)."""
    project = get_accessible_project(db, project_id, current_user)
    if project.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the project owner or admin can delete it.")
    db.delete(project)
    db.commit()
    invalidate_project_caches(project_id)


@router.get("/{project_id}/members", response_model=List[ProjectMemberOut])
def list_members(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ProjectMemberOut]:
    """List members belonging to a project."""
    get_accessible_project(db, project_id, current_user)
    rows = (
        db.query(ProjectMember, User)
        .join(User, ProjectMember.user_id == User.id)
        .filter(ProjectMember.project_id == project_id)
        .all()
    )
    return [
        ProjectMemberOut(
            user_id=user.id,
            username=user.username,
            full_name=user.full_name,
            email=user.email,
            role=member.role,
        )
        for member, user in rows
    ]


@router.post("/{project_id}/members", response_model=ProjectMemberOut, status_code=201)
def add_member(
    project_id: int,
    payload: ProjectMemberAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectMemberOut:
    """Add an existing user to a project."""
    get_accessible_project(db, project_id, current_user)
    ident = payload.username_or_email.strip()
    user = (
        db.query(User)
        .filter(or_(User.username == ident, User.email == ident.lower()))
        .first()
    )
    if user is None:
        raise HTTPException(status_code=404, detail="Target user not found.")

    existing = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user.id)
        .first()
    )
    if existing is not None:
        existing.role = payload.role
        db.commit()
        return ProjectMemberOut(
            user_id=user.id,
            username=user.username,
            full_name=user.full_name,
            email=user.email,
            role=existing.role,
        )

    member = ProjectMember(project_id=project_id, user_id=user.id, role=payload.role)
    db.add(member)
    db.commit()
    return ProjectMemberOut(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        role=member.role,
    )


# --- Collaborative Documents ---
@router.get("/{project_id}/documents", response_model=List[DocumentOut])
def list_documents(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[DocumentOut]:
    get_accessible_project(db, project_id, current_user)
    docs = (
        db.query(DocumentPage)
        .filter(DocumentPage.project_id == project_id)
        .order_by(DocumentPage.updated_at.desc())
        .all()
    )
    return [DocumentOut.model_validate(d) for d in docs]


@router.post("/{project_id}/documents", response_model=DocumentOut, status_code=201)
async def create_document(
    project_id: int,
    payload: DocumentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    get_accessible_project(db, project_id, current_user)
    doc = DocumentPage(
        project_id=project_id,
        title=payload.title,
        content=payload.content,
        last_edited_by_id=current_user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    out = DocumentOut.model_validate(doc)
    await ws_manager.broadcast_project(
        project_id, {"event": "document_updated", "document": out.model_dump(mode="json")}
    )
    return out


@router.patch("/{project_id}/documents/{doc_id}", response_model=DocumentOut)
async def update_document(
    project_id: int,
    doc_id: int,
    payload: DocumentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    get_accessible_project(db, project_id, current_user)
    doc = (
        db.query(DocumentPage)
        .filter(DocumentPage.id == doc_id, DocumentPage.project_id == project_id)
        .first()
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(doc, field, value)
    doc.last_edited_by_id = current_user.id
    db.commit()
    db.refresh(doc)
    out = DocumentOut.model_validate(doc)
    await ws_manager.broadcast_project(
        project_id, {"event": "document_updated", "document": out.model_dump(mode="json")}
    )
    return out


# --- Workflow Rules ---
@router.get("/{project_id}/workflows", response_model=List[WorkflowRuleOut])
def list_workflows(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[WorkflowRuleOut]:
    get_accessible_project(db, project_id, current_user)
    rules = db.query(WorkflowRule).filter(WorkflowRule.project_id == project_id).all()
    return [WorkflowRuleOut.model_validate(r) for r in rules]


@router.post("/{project_id}/workflows", response_model=WorkflowRuleOut, status_code=201)
def create_workflow(
    project_id: int,
    payload: WorkflowRuleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowRuleOut:
    get_accessible_project(db, project_id, current_user)
    rule = WorkflowRule(project_id=project_id, **payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return WorkflowRuleOut.model_validate(rule)


@router.delete("/{project_id}/workflows/{rule_id}", status_code=204)
def delete_workflow(
    project_id: int,
    rule_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    get_accessible_project(db, project_id, current_user)
    rule = (
        db.query(WorkflowRule)
        .filter(WorkflowRule.id == rule_id, WorkflowRule.project_id == project_id)
        .first()
    )
    if rule is None:
        raise HTTPException(status_code=404, detail="Workflow rule not found.")
    db.delete(rule)
    db.commit()


# --- Exports (CSV / PDF) ---
@router.get("/{project_id}/export/csv")
def export_csv(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    project = get_accessible_project(db, project_id, current_user)
    tasks = db.query(Task).filter(Task.project_id == project_id).order_by(Task.id.asc()).all()
    csv_bytes = export_tasks_csv(project, tasks)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{project.key.lower()}-tasks.csv"'},
    )


@router.get("/{project_id}/export/pdf")
def export_pdf(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    project = get_accessible_project(db, project_id, current_user)
    tasks = db.query(Task).filter(Task.project_id == project_id).order_by(Task.id.asc()).all()
    pdf_bytes = export_tasks_pdf(project, tasks)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{project.key.lower()}-report.pdf"'},
    )


@router.get("/{project_id}/activity")
def list_activity(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    get_accessible_project(db, project_id, current_user)
    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.project_id == project_id)
        .order_by(ActivityLog.created_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": log.id,
            "event_type": log.event_type,
            "summary": log.summary,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]
