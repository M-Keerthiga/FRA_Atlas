from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, ForeignKey, JSON, Text, func, true
)
from sqlalchemy.orm import relationship

from .base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(Text, unique=True, nullable=False, index=True)
    email = Column(Text, unique=True, nullable=False)
    full_name = Column(Text, nullable=False)
    hashed_password = Column(Text, nullable=False)
    role = Column(Text, nullable=False, default="readonly_user")
    designation = Column(Text, nullable=True)
    department = Column(Text, nullable=True)
    preferred_language = Column(Text, nullable=False, default="en")

    assigned_state_id = Column(BigInteger, ForeignKey("states.id"), nullable=True)
    assigned_district_id = Column(BigInteger, ForeignKey("districts.id"), nullable=True)
    assigned_block_id = Column(BigInteger, ForeignKey("blocks.id"), nullable=True)
    assigned_village_id = Column(BigInteger, ForeignKey("villages.id"), nullable=True)

    is_active = Column(Boolean, nullable=False, server_default=true())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_login_at = Column(DateTime(timezone=True), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    username = Column(Text, nullable=True)
    user_role = Column(Text, nullable=True)
    action = Column(Text, nullable=False)
    entity_type = Column(Text, nullable=False)
    entity_id = Column(Text, nullable=True)
    details_json = Column(JSON, nullable=True)
    ip_address = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
