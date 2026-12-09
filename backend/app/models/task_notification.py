from sqlalchemy import (
    BigInteger, Boolean, Column, Date, DateTime, ForeignKey, Text, false, func
)
from sqlalchemy.orm import relationship

from .base import Base


class TaskItem(Base):
    __tablename__ = "tasks"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    title = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    task_type = Column(Text, nullable=False, default="claim_verification")
    # claim_verification, document_review, field_inspection, scheme_convergence, appeal_hearing
    claim_id = Column(BigInteger, ForeignKey("fra_claims.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(BigInteger, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    assigned_to_user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_by_user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    due_date = Column(Date, nullable=True)
    status = Column(Text, nullable=False, default="pending", index=True)  # pending, in_progress, completed, overdue
    priority = Column(Text, nullable=False, default="Medium")  # High, Medium, Low
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    claim = relationship("FraClaim")
    assigned_to = relationship("User", foreign_keys=[assigned_to_user_id])
    assigned_by = relationship("User", foreign_keys=[assigned_by_user_id])


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(Text, nullable=False)
    message = Column(Text, nullable=False)
    category = Column(Text, nullable=False, default="system")
    # claim_assigned, verification_due, missing_docs, delayed_processing, digitization_done, ai_recommendation, report_ready
    entity_type = Column(Text, nullable=True)
    entity_id = Column(Text, nullable=True)
    is_read = Column(Boolean, nullable=False, server_default=false())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
