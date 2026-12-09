from sqlalchemy import (
    BigInteger, Column, DateTime, Float, ForeignKey, Integer, JSON, Text, func
)
from sqlalchemy.orm import relationship

from .base import Base


class DocumentRecord(Base):
    __tablename__ = "documents"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    claim_id = Column(BigInteger, ForeignKey("fra_claims.id", ondelete="SET NULL"), nullable=True, index=True)
    original_filename = Column(Text, nullable=False)
    stored_filename = Column(Text, nullable=False)
    file_type = Column(Text, nullable=False)  # pdf, png, jpg, jpeg, tiff, docx
    file_size_bytes = Column(BigInteger, nullable=True)
    storage_path = Column(Text, nullable=False)
    page_count = Column(Integer, nullable=True)

    detected_language = Column(Text, nullable=True)
    ocr_engine = Column(Text, nullable=True)
    # uploaded, processing, ocr_completed, extraction_completed, requires_manual_verification, verified, failed
    ocr_status = Column(Text, nullable=False, default="uploaded", index=True)
    extracted_text = Column(Text, nullable=True)
    translated_text = Column(Text, nullable=True)
    target_language = Column(Text, nullable=True)
    extraction_confidence = Column(Float, nullable=True)

    extracted_fields_json = Column(JSON, nullable=True)
    verified_fields_json = Column(JSON, nullable=True)
    pages_json = Column(JSON, nullable=True)
    warnings_json = Column(JSON, nullable=True)

    verification_status = Column(Text, nullable=False, default="pending_review")
    verified_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    uploaded_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    claim = relationship("FraClaim", back_populates="documents")
