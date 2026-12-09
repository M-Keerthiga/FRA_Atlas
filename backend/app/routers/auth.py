from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.security import (
    ROLES,
    create_access_token,
    get_current_user,
    get_portal_type,
    get_user_assigned_block_ids,
    hash_password,
    record_audit_log,
    require_roles,
    verify_password,
)
from app.db import get_db
from app.models import Block, District, State, User
from app.schemas import (
    ApplicantRegisterRequest,
    LoginRequest,
    RegisterUserRequest,
    TokenResponse,
    UserBlockSummary,
    UserOut,
)

router = APIRouter(tags=["auth"])


def serialize_user(db: Session, user: User) -> UserOut:
    block_ids = get_user_assigned_block_ids(db, user)
    assigned_blocks: list[UserBlockSummary] = []
    if block_ids:
        rows = (
            db.query(Block, District, State)
            .join(District, District.id == Block.district_id)
            .join(State, State.id == District.state_id)
            .filter(Block.id.in_(block_ids))
            .order_by(Block.name.asc())
            .all()
        )
        for blk, dist, st in rows:
            assigned_blocks.append(
                UserBlockSummary(
                    id=blk.id,
                    name=blk.name,
                    district_id=dist.id,
                    district_name=dist.name,
                    state_id=st.id,
                    state_name=st.name,
                )
            )
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        portal_type=get_portal_type(user.role),
        designation=user.designation,
        department=user.department,
        contact_number=user.contact_number,
        residential_address=user.residential_address,
        preferred_language=user.preferred_language,
        assigned_state_id=user.assigned_state_id,
        assigned_district_id=user.assigned_district_id,
        assigned_block_id=user.assigned_block_id,
        assigned_village_id=user.assigned_village_id,
        assigned_blocks=assigned_blocks,
        is_active=user.is_active,
    )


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
    return TokenResponse(access_token=token, user=serialize_user(db, user))


@router.post("/api/auth/register-applicant", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_applicant(payload: ApplicantRegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    uname = payload.username.strip()
    email = payload.email.strip()
    if db.query(User).filter((User.username == uname) | (User.email == email)).first():
        raise HTTPException(status_code=409, detail="Username or email already exists.")

    user = User(
        username=uname,
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role="applicant",
        designation="Citizen / Forest Rights Applicant",
        department="Viewer / Applicant Portal",
        contact_number=payload.contact_number,
        residential_address=payload.residential_address,
        preferred_language=payload.preferred_language or "en",
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        user=user,
        action="register_applicant",
        entity_type="user",
        entity_id=user.id,
        details={"username": user.username},
        request=request,
    )
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": user.username, "role": user.role, "uid": user.id})
    return TokenResponse(access_token=token, user=serialize_user(db, user))


@router.get("/api/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    return serialize_user(db, current_user)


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
    if payload.assigned_block_id:
        from app.models import OfficerBlockAssignment
        db.add(OfficerBlockAssignment(user_id=user.id, block_id=payload.assigned_block_id, assigned_by_user_id=current_user.id))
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
    return serialize_user(db, user)


@router.get("/api/users")
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "system_admin", "state_admin", "state_officer", "district_officer")),
) -> dict:
    users = db.query(User).order_by(User.id.asc()).all()
    return {"items": [serialize_user(db, u).model_dump() for u in users]}
