from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.security import (
    WRITE_ROLES,
    get_current_user,
    get_optional_user,
    record_audit_log,
    require_roles,
)
from app.db import get_db
from app.models import AuditLog, FraClaim, Notification, TaskItem, User
from app.schemas import TaskCreateRequest, TaskUpdateRequest

router = APIRouter(tags=["tasks", "notifications", "audit"])


def _serialize_task(t: TaskItem) -> dict[str, Any]:
    return {
        "id": t.id,
        "title": t.title,
        "description": t.description,
        "task_type": t.task_type,
        "claim_id": t.claim_id,
        "claim_number": t.claim.claim_number if t.claim else None,
        "document_id": t.document_id,
        "assigned_to_user_id": t.assigned_to_user_id,
        "assigned_to_name": t.assigned_to.full_name if t.assigned_to else None,
        "assigned_by_user_id": t.assigned_by_user_id,
        "assigned_by_name": t.assigned_by.full_name if t.assigned_by else None,
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "status": t.status,
        "priority": t.priority,
        "remarks": t.remarks,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "updated_at": t.updated_at.isoformat() if t.updated_at else None,
    }


@router.get("/api/tasks")
def list_tasks(
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    assigned_to_user_id: int | None = Query(default=None),
    claim_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    q = db.query(TaskItem)
    if status:
        q = q.filter(TaskItem.status == status)
    if priority:
        q = q.filter(TaskItem.priority == priority)
    if assigned_to_user_id:
        q = q.filter(TaskItem.assigned_to_user_id == assigned_to_user_id)
    if claim_id:
        q = q.filter(TaskItem.claim_id == claim_id)
    items = q.order_by(TaskItem.id.desc()).limit(limit).all()
    return {"items": [_serialize_task(t) for t in items], "count": len(items)}


@router.post("/api/tasks", status_code=201)
def create_task(
    payload: TaskCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    if payload.claim_id and not db.query(FraClaim).filter(FraClaim.id == payload.claim_id).first():
        raise HTTPException(status_code=404, detail="Referenced claim not found.")

    task = TaskItem(
        title=payload.title.strip(),
        description=payload.description,
        task_type=payload.task_type,
        claim_id=payload.claim_id,
        document_id=payload.document_id,
        assigned_to_user_id=payload.assigned_to_user_id,
        assigned_by_user_id=current_user.id,
        due_date=payload.due_date,
        status="pending",
        priority=payload.priority,
    )
    db.add(task)
    db.flush()

    if payload.assigned_to_user_id:
        db.add(
            Notification(
                user_id=payload.assigned_to_user_id,
                title=f"New Task Assigned: {task.title}",
                message=task.description or f"Priority: {task.priority}. Assigned by {current_user.full_name}.",
                category="claim_assigned",
                entity_type="task",
                entity_id=str(task.id),
            )
        )

    record_audit_log(
        db,
        user=current_user,
        action="create_task",
        entity_type="task",
        entity_id=task.id,
        details={"title": task.title, "priority": task.priority},
        request=request,
    )
    db.commit()
    db.refresh(task)
    return _serialize_task(task)


@router.patch("/api/tasks/{task_id}")
def update_task(
    task_id: int,
    payload: TaskUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> dict[str, Any]:
    task = db.query(TaskItem).filter(TaskItem.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, val)

    record_audit_log(
        db,
        user=current_user,
        action="update_task",
        entity_type="task",
        entity_id=task.id,
        details=payload.model_dump(exclude_unset=True, mode="json"),
        request=request,
    )
    db.commit()
    db.refresh(task)
    return _serialize_task(task)


@router.delete("/api/tasks/{task_id}")
def delete_task(
    task_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer", "district_officer")),
) -> dict[str, str]:
    task = db.query(TaskItem).filter(TaskItem.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    db.delete(task)
    record_audit_log(db, user=current_user, action="delete_task", entity_type="task", entity_id=task_id, request=request)
    db.commit()
    return {"status": "deleted"}


@router.get("/api/notifications")
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict[str, Any]:
    q = db.query(Notification)
    if current_user:
        q = q.filter((Notification.user_id == current_user.id) | (Notification.user_id.is_(None)))
    else:
        q = q.filter(Notification.user_id.is_(None))
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))
    items = q.order_by(Notification.created_at.desc()).limit(limit).all()
    unread_count = sum(1 for n in items if not n.is_read)
    return {
        "items": [
            {
                "id": n.id,
                "user_id": n.user_id,
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "entity_type": n.entity_type,
                "entity_id": n.entity_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
        "unread_count": unread_count,
        "count": len(items),
    }


@router.post("/api/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if n.user_id is not None and n.user_id != current_user.id and current_user.role not in {"super_admin", "system_admin"}:
        raise HTTPException(status_code=403, detail="Cannot modify another user's notification.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.get("/api/audit-logs")
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer", "district_officer")),
) -> dict[str, Any]:
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "username": r.username,
                "user_role": r.user_role,
                "action": r.action,
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "details": r.details_json,
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
        "count": len(rows),
    }
