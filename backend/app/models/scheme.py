from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, Float, ForeignKey, JSON, Text, func, true
)
from sqlalchemy.orm import relationship

from .base import Base


class GovernmentScheme(Base):
    __tablename__ = "government_schemes"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    scheme_code = Column(Text, unique=True, nullable=False, index=True)
    name = Column(Text, nullable=False)
    ministry = Column(Text, nullable=True)
    department = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    eligibility_criteria_json = Column(JSON, nullable=False)
    beneficiary_category = Column(Text, nullable=False)  # Individual, Community, Village, Both
    applicable_geography = Column(Text, nullable=True)
    required_documents_json = Column(JSON, nullable=True)
    benefits = Column(Text, nullable=True)
    application_procedure = Column(Text, nullable=True)
    official_reference = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, server_default=true())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    recommendations = relationship("SchemeRecommendation", back_populates="scheme")


class SchemeRecommendation(Base):
    __tablename__ = "scheme_recommendations"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    claim_id = Column(BigInteger, ForeignKey("fra_claims.id", ondelete="CASCADE"), nullable=True, index=True)
    village_id = Column(BigInteger, ForeignKey("villages.id", ondelete="CASCADE"), nullable=True, index=True)
    scheme_id = Column(BigInteger, ForeignKey("government_schemes.id", ondelete="CASCADE"), nullable=False)

    eligibility_status = Column(Text, nullable=False)  # Eligible, Potentially Eligible, Needs Info, Not Applicable
    match_score = Column(Float, nullable=True)
    reason = Column(Text, nullable=False)
    missing_info_json = Column(JSON, nullable=True)
    required_documents_json = Column(JSON, nullable=True)
    priority = Column(Text, nullable=False, default="Medium")  # High, Medium, Low
    next_step = Column(Text, nullable=True)
    model_version = Column(Text, nullable=False, default="deterministic-scheme-matcher-v1")

    officer_action = Column(Text, nullable=True)  # accepted, deferred, overridden
    officer_notes = Column(Text, nullable=True)
    reviewed_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    scheme = relationship("GovernmentScheme", back_populates="recommendations")
    claim = relationship("FraClaim")
    village = relationship("Village")
