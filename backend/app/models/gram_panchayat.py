from sqlalchemy import (
    BigInteger, Column, ForeignKey, Text,
    UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from .base import Base


class GramPanchayat(Base):
    __tablename__ = "gram_panchayats"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    block_id = Column(BigInteger, ForeignKey("blocks.id"), nullable=False)
    name = Column(Text, nullable=False)
    lgd_code = Column(Text, nullable=True)

    boundary = Column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint("block_id", "name"),
        Index(
            "idx_gram_panchayats_boundary",
            "boundary",
            postgresql_using="gist"
        ),
    )

    block = relationship("Block", back_populates="gram_panchayats")
    villages = relationship("Village", back_populates="gram_panchayat")
    claims = relationship("FraClaim", back_populates="gram_panchayat")
