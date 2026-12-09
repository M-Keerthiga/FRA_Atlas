from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, Float, ForeignKey, JSON, Text, func, true
)
from sqlalchemy.orm import relationship

from .base import Base


class FraRuleDefinition(Base):
    __tablename__ = "fra_rule_definitions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    rule_code = Column(Text, unique=True, nullable=False, index=True)
    section_reference = Column(Text, nullable=False)
    claim_type = Column(Text, nullable=False)  # IFR, CR, CFR, ALL
    title = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    is_legal_requirement = Column(Boolean, nullable=False, server_default=true())
    criteria_json = Column(JSON, nullable=False)
    is_active = Column(Boolean, nullable=False, server_default=true())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AiAssessment(Base):
    __tablename__ = "ai_assessments"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    claim_id = Column(BigInteger, ForeignKey("fra_claims.id", ondelete="CASCADE"), nullable=True, index=True)
    village_id = Column(BigInteger, ForeignKey("villages.id", ondelete="CASCADE"), nullable=True, index=True)
    district_id = Column(BigInteger, ForeignKey("districts.id", ondelete="CASCADE"), nullable=True, index=True)

    assessment_type = Column(Text, nullable=False)  # eligibility, prioritization, village_insight
    result_status = Column(Text, nullable=False)
    score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    explanation = Column(Text, nullable=False)
    evidence_json = Column(JSON, nullable=True)
    missing_info_json = Column(JSON, nullable=True)
    human_verification_required = Column(Boolean, nullable=False, server_default=true())
    model_version = Column(Text, nullable=False, default="fra-rules-engine-v1")

    officer_feedback = Column(Text, nullable=True)
    officer_decision = Column(Text, nullable=True)  # accepted, overridden, noted
    reviewed_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    claim = relationship("FraClaim", back_populates="assessments")
