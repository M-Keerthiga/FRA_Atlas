from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, ForeignKey, Numeric, Text, false, func
)
from sqlalchemy.orm import relationship

from .base import Base


class Community(Base):
    __tablename__ = "communities"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    state_id = Column(BigInteger, ForeignKey("states.id"), nullable=False)
    district_id = Column(BigInteger, ForeignKey("districts.id"), nullable=True)
    block_id = Column(BigInteger, ForeignKey("blocks.id"), nullable=True)
    village_id = Column(BigInteger, ForeignKey("villages.id"), nullable=True)

    name = Column(Text, nullable=False)
    community_type = Column(Text, nullable=False, default="ST")  # ST, OTFD, PVTG
    clan_name = Column(Text, nullable=True)
    households_count = Column(BigInteger, nullable=True)
    population = Column(BigInteger, nullable=True)
    primary_livelihood = Column(Text, nullable=True)
    forest_dependence_notes = Column(Text, nullable=True)
    cfr_area_ha = Column(Numeric, nullable=True)
    is_pvtg = Column(Boolean, nullable=False, server_default=false())
    data_origin = Column(Text, nullable=False, default="official_reference")
    source_id = Column(BigInteger, ForeignKey("data_sources.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    village = relationship("Village", back_populates="communities")
    state = relationship("State")
    district = relationship("District")
    block = relationship("Block")
