from sqlalchemy import (
    BigInteger,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    Text,
    CheckConstraint,
    Index,
    func
)
from sqlalchemy.orm import relationship

from .base import Base


class FraStatistics(Base):
    __tablename__ = "fra_statistics"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    state_id = Column(
        BigInteger,
        ForeignKey("states.id"),
        nullable=True
    )

    district_id = Column(
        BigInteger,
        ForeignKey("districts.id"),
        nullable=True
    )

    block_id = Column(
        BigInteger,
        ForeignKey("blocks.id"),
        nullable=True
    )

    village_id = Column(
        BigInteger,
        ForeignKey("villages.id"),
        nullable=True
    )

    report_date = Column(Date, nullable=True)

    claims_received = Column(BigInteger, nullable=True)
    claims_approved = Column(BigInteger, nullable=True)
    claims_pending = Column(BigInteger, nullable=True)
    claims_rejected = Column(BigInteger, nullable=True)

    ifr_claims = Column(BigInteger, nullable=True)
    cr_claims = Column(BigInteger, nullable=True)
    cfr_claims = Column(BigInteger, nullable=True)

    forest_area_ha = Column(Numeric, nullable=True)
    agricultural_land_ha = Column(Numeric, nullable=True)

    source_id = Column(
        BigInteger,
        ForeignKey("data_sources.id"),
        nullable=True
    )

    source_row_reference = Column(Text, nullable=True)

    imported_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "claims_received IS NULL OR claims_received >= 0"
        ),
        CheckConstraint(
            "claims_approved IS NULL OR claims_approved >= 0"
        ),
        CheckConstraint(
            "claims_pending IS NULL OR claims_pending >= 0"
        ),
        CheckConstraint(
            "claims_rejected IS NULL OR claims_rejected >= 0"
        ),
        Index("idx_fra_statistics_report_date", "report_date"),
        Index(
            "idx_fra_statistics_geo",
            "state_id",
            "district_id",
            "block_id",
            "village_id"
        ),
    )

    state = relationship(
        "State",
        back_populates="fra_statistics"
    )

    district = relationship(
        "District",
        back_populates="fra_statistics"
    )

    block = relationship(
        "Block",
        back_populates="fra_statistics"
    )

    village = relationship(
        "Village",
        back_populates="fra_statistics"
    )

    data_source = relationship(
        "DataSource",
        back_populates="fra_statistics"
    )