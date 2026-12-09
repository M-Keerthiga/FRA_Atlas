from sqlalchemy import (
    BigInteger, Boolean, Column, Float, ForeignKey, Numeric, Text,
    UniqueConstraint, Index, false
)
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from .base import Base


class District(Base):
    __tablename__ = "districts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    state_id = Column(BigInteger, ForeignKey("states.id"), nullable=False)
    code = Column(Text, nullable=True)
    name = Column(Text, nullable=False)
    lgd_code = Column(Text, nullable=True)
    centroid_lat = Column(Float, nullable=True)
    centroid_lon = Column(Float, nullable=True)
    forest_area_ha = Column(Numeric, nullable=True)
    agricultural_land_ha = Column(Numeric, nullable=True)
    is_lwe = Column(Boolean, nullable=False, server_default=false())
    fra_potential_villages = Column(BigInteger, nullable=True)
    potential_ifr_sqkm = Column(Numeric, nullable=True)
    potential_cfr_sqkm = Column(Numeric, nullable=True)

    boundary = Column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint("state_id", "name"),
        Index(
            "idx_districts_boundary",
            "boundary",
            postgresql_using="gist"
        ),
    )

    state = relationship("State", back_populates="districts")
    blocks = relationship("Block", back_populates="district")
    fra_statistics = relationship("FraStatistics", back_populates="district")
    claims = relationship("FraClaim", back_populates="district")
    fact_sheets = relationship("DistrictFactSheet", back_populates="district")