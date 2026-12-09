from sqlalchemy import (
    BigInteger, Boolean, Column, Date, DateTime, Float, ForeignKey, Index,
    JSON, Numeric, Text, false, func
)
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from .base import Base


class FraClaim(Base):
    __tablename__ = "fra_claims"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    claim_number = Column(Text, unique=True, nullable=False, index=True)
    claim_type = Column(Text, nullable=False)  # IFR, CR, CFR

    applicant_name = Column(Text, nullable=False)
    spouse_name = Column(Text, nullable=True)
    father_or_mother_name = Column(Text, nullable=True)
    contact_number = Column(Text, nullable=True)
    residential_address = Column(Text, nullable=True)
    gram_sabha_name = Column(Text, nullable=True)
    household_id = Column(Text, nullable=True)
    claimant_category = Column(Text, nullable=True)  # FDST, OTFD, PVTG, Community
    tribe_or_community = Column(Text, nullable=True)

    state_id = Column(BigInteger, ForeignKey("states.id"), nullable=False)
    district_id = Column(BigInteger, ForeignKey("districts.id"), nullable=False)
    block_id = Column(BigInteger, ForeignKey("blocks.id"), nullable=True)
    gram_panchayat_id = Column(BigInteger, ForeignKey("gram_panchayats.id"), nullable=True)
    village_id = Column(BigInteger, ForeignKey("villages.id"), nullable=True)

    application_date = Column(Date, nullable=True)
    occupied_before_cutoff = Column(Boolean, nullable=True)  # Dec 13, 2005
    otfd_three_generations_verified = Column(Boolean, nullable=True)

    # Statutory statuses: submitted, under_verification, pending_gram_sabha,
    # pending_sdlc, pending_dlc, approved, rejected, returned_for_correction, appealed
    claim_status = Column(Text, nullable=False, default="submitted", index=True)
    # Processing stages: frc_filed, gram_sabha, sdlc, dlc, title_issued, appeal_sdlc, appeal_dlc
    processing_stage = Column(Text, nullable=False, default="frc_filed")

    land_area_claimed_ha = Column(Numeric, nullable=True)
    area_unit = Column(Text, nullable=False, server_default="'ha'")
    area_habitation_ha = Column(Numeric, nullable=True)
    area_cultivation_ha = Column(Numeric, nullable=True)
    survey_number = Column(Text, nullable=True)
    compartment_number = Column(Text, nullable=True)
    claim_description = Column(Text, nullable=True)
    location_description = Column(Text, nullable=True)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    location = Column(Geometry("POINT", srid=4326, spatial_index=False), nullable=True)
    boundary = Column(Geometry("MULTIPOLYGON", srid=4326, spatial_index=False), nullable=True)
    boundary_verified = Column(Boolean, nullable=False, server_default=false())

    verification_status = Column(Text, nullable=False, default="pending")
    gram_sabha_recommendation = Column(Text, nullable=True)
    sdlc_recommendation = Column(Text, nullable=True)
    dlc_decision = Column(Text, nullable=True)
    approval_date = Column(Date, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    returned_reason = Column(Text, nullable=True)

    missing_documents = Column(JSON, nullable=True)
    requested_documents = Column(JSON, nullable=True)
    evidence_submitted = Column(JSON, nullable=True)

    field_verification_notes = Column(Text, nullable=True)
    field_verified_at = Column(DateTime(timezone=True), nullable=True)
    field_verified_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)

    priority_score = Column(Float, nullable=True)
    priority_category = Column(Text, nullable=True)  # High, Medium, Low
    priority_factors_json = Column(JSON, nullable=True)
    priority_override_score = Column(Float, nullable=True)
    priority_override_reason = Column(Text, nullable=True)

    officer_remarks = Column(Text, nullable=True)
    data_origin = Column(Text, nullable=False, default="officer_entry")  # digitized, official_import, officer_entry
    source_id = Column(BigInteger, ForeignKey("data_sources.id"), nullable=True)
    created_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("idx_fra_claims_location", "location", postgresql_using="gist"),
        Index("idx_fra_claims_boundary", "boundary", postgresql_using="gist"),
        Index("idx_fra_claims_geo", "state_id", "district_id", "block_id", "village_id"),
    )

    state = relationship("State", back_populates="claims")
    district = relationship("District", back_populates="claims")
    block = relationship("Block", back_populates="claims")
    gram_panchayat = relationship("GramPanchayat", back_populates="claims")
    village = relationship("Village", back_populates="claims")
    history = relationship("ClaimStageHistory", back_populates="claim", order_by="ClaimStageHistory.changed_at", cascade="all, delete-orphan", passive_deletes=True)
    documents = relationship("DocumentRecord", back_populates="claim")
    assessments = relationship("AiAssessment", back_populates="claim", cascade="all, delete-orphan", passive_deletes=True)


class ClaimStageHistory(Base):
    __tablename__ = "claim_stage_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    claim_id = Column(BigInteger, ForeignKey("fra_claims.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = Column(Text, nullable=True)
    to_status = Column(Text, nullable=False)
    from_stage = Column(Text, nullable=True)
    to_stage = Column(Text, nullable=False)
    remarks = Column(Text, nullable=True)
    changed_by_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    changed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    claim = relationship("FraClaim", back_populates="history")
