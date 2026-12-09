from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.security import (
    ROLES,
    create_access_token,
    get_current_user,
    hash_password,
    record_audit_log,
    require_roles,
    verify_password,
)
from app.db import get_db
from app.models import User
from app.schemas import LoginRequest, RegisterUserRequest, TokenResponse, UserOut

router = APIRouter(tags=["auth"])


@router.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive.")

    user.last_login_at = datetime.now(timezone.utc)
    record_audit_log(
        db,
        user=user,
        action="login",
        entity_type="user",
        entity_id=user.id,
        details={"role": user.role},
        request=request,
    )
    db.commit()

    token = create_access_token({"sub": user.username, "role": user.role, "uid": user.id})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/api/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.post("/api/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterUserRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer")),
) -> UserOut:
    if payload.role not in ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role '{payload.role}'. Must be one of {ROLES}.")
    if payload.role in {"super_admin", "system_admin"} and current_user.role not in {"super_admin", "system_admin"}:
        raise HTTPException(status_code=403, detail="Only system/super admin can create another admin user.")

    if db.query(User).filter((User.username == payload.username) | (User.email == payload.email)).first():
        raise HTTPException(status_code=409, detail="Username or email already exists.")

    user = User(
        username=payload.username.strip(),
        email=payload.email.strip(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
        designation=payload.designation,
        department=payload.department,
        preferred_language=payload.preferred_language,
        assigned_state_id=payload.assigned_state_id,
        assigned_district_id=payload.assigned_district_id,
        assigned_block_id=payload.assigned_block_id,
        assigned_village_id=payload.assigned_village_id,
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        user=current_user,
        action="create_user",
        entity_type="user",
        entity_id=user.id,
        details={"username": user.username, "role": user.role},
        request=request,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/api/users")
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer", "district_officer")),
) -> dict:
    users = db.query(User).order_by(User.id.asc()).all()
    return {"items": [UserOut.model_validate(u).model_dump() for u in users]}
