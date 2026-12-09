from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import bcrypt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import AuditLog, User

ROLES = [
    "super_admin",
    "system_admin",
    "state_admin",
    "state_officer",
    "district_officer",
    "block_officer",
    "gram_sabha_user",
    "readonly_user",
]

WRITE_ROLES = {
    "super_admin",
    "system_admin",
    "state_admin",
    "state_officer",
    "district_officer",
    "block_officer",
    "gram_sabha_user",
}

DECISION_ROLES = {
    "super_admin",
    "system_admin",
    "state_admin",
    "state_officer",
    "district_officer",
    "block_officer",
}

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    pw_bytes = password.encode("utf-8")[:72]
    return bcrypt.hashpw(pw_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        pw_bytes = plain_password.encode("utf-8")[:72]
        return bcrypt.checkpw(pw_bytes, hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(data: dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        username = payload.get("sub")
        if not username:
            return None
    except JWTError:
        return None
    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    return user


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_token(credentials.credentials)
        username = payload.get("sub")
        if not username:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc

    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def require_roles(*allowed_roles: str):
    def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' is not authorized for this action.",
            )
        return user
    return _checker


def enforce_claim_geo_scope(claim: Any, user: Optional[User]) -> None:
    if not user or user.role in {"super_admin", "system_admin", "readonly_user"}:
        return
    if user.role in {"state_admin", "state_officer"} and user.assigned_state_id and claim.state_id != user.assigned_state_id:
        raise HTTPException(status_code=403, detail="Access denied outside assigned state")
    if user.role == "district_officer" and user.assigned_district_id and claim.district_id != user.assigned_district_id:
        raise HTTPException(status_code=403, detail="Access denied outside assigned district")
    if user.role == "block_officer" and user.assigned_block_id and claim.block_id != user.assigned_block_id:
        raise HTTPException(status_code=403, detail="Access denied outside assigned block")
    if user.role == "gram_sabha_user" and user.assigned_village_id and claim.village_id != user.assigned_village_id:
        raise HTTPException(status_code=403, detail="Access denied outside assigned village")


def apply_claim_geo_filter(query: Any, model: Any, user: Optional[User]) -> Any:
    if not user or user.role in {"super_admin", "system_admin", "readonly_user"}:
        return query
    if user.role in {"state_admin", "state_officer"} and user.assigned_state_id:
        return query.filter(model.state_id == user.assigned_state_id)
    if user.role == "district_officer" and user.assigned_district_id:
        return query.filter(model.district_id == user.assigned_district_id)
    if user.role == "block_officer" and user.assigned_block_id:
        return query.filter(model.block_id == user.assigned_block_id)
    if user.role == "gram_sabha_user" and user.assigned_village_id:
        return query.filter(model.village_id == user.assigned_village_id)
    return query


def can_view_sensitive_pii(user: Optional[User]) -> bool:
    return bool(user and user.role in {"super_admin", "system_admin", "state_admin", "state_officer", "district_officer", "block_officer", "gram_sabha_user"})


def mask_name(value: Optional[str]) -> Optional[str]:
    if not value:
        return value
    parts = value.strip().split()
    return " ".join(p[0] + "*" * max(2, len(p) - 1) for p in parts)


def record_audit_log(
    db: Session,
    *,
    user: Optional[User],
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    request: Optional[Request] = None,
) -> None:
    ip = request.client.host if request and request.client else None
    entry = AuditLog(
        user_id=user.id if user else None,
        username=user.username if user else "anonymous",
        user_role=user.role if user else "public",
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details_json=details or {},
        ip_address=ip,
    )
    db.add(entry)
