from sqlalchemy import (
    BigInteger, Column, Date, DateTime, ForeignKey, JSON, Text, func
)
from sqlalchemy.orm import relationship

from .base import Base


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    complaint_number = Column(Text, unique=True, nullable=False, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    claim_id = Column(BigInteger, ForeignKey("fra_claims.id", ondelete="SET NULL"), nullable=True, index=True)
    claim_number_ref = Column(Text, nullable=True)

    applicant_name = Column(Text, nullable=False)
    contact_number = Column(Text, nullable=False)
    residential_address = Column(Text, nullable=False)

    state_id = Column(BigInteger, ForeignKey("states.id"), nullable=True)
    district_id = Column(BigInteger, ForeignKey("districts.id"), nullable=True)
    block_id = Column(BigInteger, ForeignKey("blocks.id"), nullable=True, index=True)
    village_id = Column(BigInteger, ForeignKey("villages.id"), nullable=True)

    category = Column(Text, nullable=False, default="delay_in_verification")
    description = Column(Text, nullable=False)
    status = Column(Text, nullable=False, default="submitted", index=True)
    # submitted, under_review, in_progress, resolved, escalated, closed
    priority = Column(Text, nullable=False, default="Medium")

    assigned_officer_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    officer_remarks = Column(Text, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    supporting_document_ids = Column(JSON, nullable=True)

    submission_date = Column(Date, nullable=False, server_default=func.current_date())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", foreign_keys=[user_id])
    assigned_officer = relationship("User", foreign_keys=[assigned_officer_id])
    claim = relationship("FraClaim")
    state = relationship("State")
    district = relationship("District")
    block = relationship("Block")
    village = relationship("Village")
    history = relationship("ComplaintHistory", back_populates="complaint", order_by="ComplaintHistory.changed_at", cascade="all, delete-orphan")


class ComplaintHistory(Base):
    __tablename__ = "complaint_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    complaint_id = Column(BigInteger, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = Column(Text, nullable=True)
    to_status = Column(Text, nullable=False)
    remarks = Column(Text, nullable=True)
    changed_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    changed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    complaint = relationship("Complaint", back_populates="history")
    changed_by = relationship("User")
