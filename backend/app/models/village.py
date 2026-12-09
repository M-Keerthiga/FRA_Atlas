from sqlalchemy import (
    BigInteger, Boolean, Column, Float, ForeignKey, Numeric, Text,
    UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from .base import Base


class Village(Base):
    __tablename__ = "villages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    block_id = Column(BigInteger, ForeignKey("blocks.id"), nullable=False)
    gram_panchayat_id = Column(BigInteger, ForeignKey("gram_panchayats.id"), nullable=True)
    name = Column(Text, nullable=False)
    lgd_code = Column(Text, nullable=True)
    population = Column(BigInteger, nullable=True)
    st_population = Column(BigInteger, nullable=True)
    households = Column(BigInteger, nullable=True)
    centroid_lat = Column(Float, nullable=True)
    centroid_lon = Column(Float, nullable=True)
    forest_area_ha = Column(Numeric, nullable=True)
    agricultural_land_ha = Column(Numeric, nullable=True)
    built_up_area_ha = Column(Numeric, nullable=True)
    water_body_area_ha = Column(Numeric, nullable=True)
    other_area_ha = Column(Numeric, nullable=True)
    elevation_min_m = Column(Float, nullable=True)
    elevation_max_m = Column(Float, nullable=True)
    elevation_mean_m = Column(Float, nullable=True)
    is_forest_village = Column(Boolean, nullable=True)
    is_fra_potential = Column(Boolean, nullable=True)

    boundary = Column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint("block_id", "name"),
        Index(
            "idx_villages_boundary",
            "boundary",
            postgresql_using="gist"
        ),
    )

    block = relationship("Block", back_populates="villages")
    gram_panchayat = relationship("GramPanchayat", back_populates="villages")
    fra_statistics = relationship("FraStatistics", back_populates="village")
    claims = relationship("FraClaim", back_populates="village")
    communities = relationship("Community", back_populates="village")