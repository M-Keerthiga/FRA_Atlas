from sqlalchemy import (
    BigInteger, Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric,
    Text, false, func
)
from sqlalchemy.orm import relationship

from .base import Base


class MprStateReport(Base):
    """Official Monthly Progress Report (MPR) state/UT level aggregates."""
    __tablename__ = "mpr_state_reports"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    state_id = Column(BigInteger, ForeignKey("states.id"), nullable=True)
    state_name_reported = Column(Text, nullable=False)
    reporting_period = Column(Text, nullable=False)
    report_date = Column(Date, nullable=False)
    annexure_ref = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    serial_no = Column(Integer, nullable=True)

    # Institutional readiness (Annexure-I)
    nodal_officer_appointed = Column(Text, nullable=True)
    sdlc_formed = Column(Text, nullable=True)
    dlc_formed = Column(Text, nullable=True)
    slmc_formed = Column(Text, nullable=True)
    act_translated = Column(Text, nullable=True)
    awareness_training = Column(Text, nullable=True)
    frc_constituted = Column(Text, nullable=True)

    # Claims received upto report_date
    ifr_claims_received = Column(BigInteger, nullable=True)
    cr_claims_received = Column(BigInteger, nullable=True)
    total_claims_received = Column(BigInteger, nullable=True)
    claims_received_current_month = Column(BigInteger, nullable=True)

    # Committee stage counts (Annexure-I)
    gs_recommended_ifr = Column(BigInteger, nullable=True)
    gs_recommended_cr = Column(BigInteger, nullable=True)
    gs_recommended_total = Column(BigInteger, nullable=True)
    sdlc_recommended_ifr = Column(BigInteger, nullable=True)
    sdlc_recommended_cr = Column(BigInteger, nullable=True)
    sdlc_recommended_total = Column(BigInteger, nullable=True)
    dlc_approved_ifr = Column(BigInteger, nullable=True)
    dlc_approved_cr = Column(BigInteger, nullable=True)
    dlc_approved_total = Column(BigInteger, nullable=True)

    # Titles distributed
    ifr_titles_distributed = Column(BigInteger, nullable=True)
    cr_titles_distributed = Column(BigInteger, nullable=True)
    total_titles_distributed = Column(BigInteger, nullable=True)
    titles_distributed_current_month = Column(BigInteger, nullable=True)

    # Land area (acres & hectares)
    ifr_land_acres = Column(Numeric, nullable=True)
    cr_land_acres = Column(Numeric, nullable=True)
    total_land_acres = Column(Numeric, nullable=True)
    ifr_land_ha = Column(Numeric, nullable=True)
    cr_land_ha = Column(Numeric, nullable=True)
    total_land_ha = Column(Numeric, nullable=True)

    # Rejections & Disposal (Annexure-I & II-B)
    ifr_rejected = Column(BigInteger, nullable=True)
    cr_rejected = Column(BigInteger, nullable=True)
    total_rejected = Column(BigInteger, nullable=True)
    total_disposed = Column(BigInteger, nullable=True)
    pct_disposed = Column(Numeric, nullable=True)
    pct_titles_distributed = Column(Numeric, nullable=True)

    is_lwe_state = Column(Boolean, nullable=False, server_default=false())
    is_total_row = Column(Boolean, nullable=False, server_default=false())
    remarks = Column(Text, nullable=True)

    source_id = Column(BigInteger, ForeignKey("data_sources.id"), nullable=True)
    imported_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    state = relationship("State", back_populates="mpr_reports")
    data_source = relationship("DataSource")


class DistrictFactSheet(Base):
    """Verified District Fact Sheet statistics from official FRA Atlas PDFs (e.g. Odisha)."""
    __tablename__ = "district_fact_sheets"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    state_id = Column(BigInteger, ForeignKey("states.id"), nullable=False)
    district_id = Column(BigInteger, ForeignKey("districts.id"), nullable=False)
    blocks_count = Column(Integer, nullable=True)
    gps_count = Column(Integer, nullable=True)
    total_villages = Column(Integer, nullable=True)
    inhabited_villages = Column(Integer, nullable=True)
    uninhabited_villages = Column(Integer, nullable=True)
    fra_potential_villages = Column(Integer, nullable=True)
    fra_non_potential_villages = Column(Integer, nullable=True)
    unsurveyed_villages = Column(Integer, nullable=True)
    forest_fringe_villages = Column(Integer, nullable=True)
    villages_with_forest_land = Column(Integer, nullable=True)
    total_forest_area_sqkm = Column(Numeric, nullable=True)
    potential_fra_area_sqkm = Column(Numeric, nullable=True)
    potential_ifr_sqkm = Column(Numeric, nullable=True)
    potential_cfr_sqkm = Column(Numeric, nullable=True)
    page_number = Column(Integer, nullable=True)
    source_id = Column(BigInteger, ForeignKey("data_sources.id"), nullable=True)
    imported_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    district = relationship("District", back_populates="fact_sheets")
    data_source = relationship("DataSource")
