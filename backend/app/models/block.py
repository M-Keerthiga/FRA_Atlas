from sqlalchemy import (
    BigInteger, Column, Float, ForeignKey, Text,
    UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from .base import Base


class Block(Base):
    __tablename__ = "blocks"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    district_id = Column(BigInteger, ForeignKey("districts.id"), nullable=False)
    name = Column(Text, nullable=False)
    lgd_code = Column(Text, nullable=True)
    centroid_lat = Column(Float, nullable=True)
    centroid_lon = Column(Float, nullable=True)

    boundary = Column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint("district_id", "name"),
        Index(
            "idx_blocks_boundary",
            "boundary",
            postgresql_using="gist"
        ),
    )

    district = relationship("District", back_populates="blocks")
    gram_panchayats = relationship("GramPanchayat", back_populates="block")
    villages = relationship("Village", back_populates="block")
    fra_statistics = relationship("FraStatistics", back_populates="block")
    claims = relationship("FraClaim", back_populates="block")