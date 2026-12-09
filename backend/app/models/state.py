from sqlalchemy import BigInteger, Column, Float, Index, Text
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from .base import Base


class State(Base):
    __tablename__ = "states"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    code = Column(Text, unique=True, nullable=True)
    name = Column(Text, unique=True, nullable=False)
    lgd_code = Column(Text, nullable=True)
    centroid_lat = Column(Float, nullable=True)
    centroid_lon = Column(Float, nullable=True)

    boundary = Column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=True
    )

    __table_args__ = (
        Index(
            "idx_states_boundary",
            "boundary",
            postgresql_using="gist"
        ),
    )

    districts = relationship("District", back_populates="state")
    fra_statistics = relationship("FraStatistics", back_populates="state")
    claims = relationship("FraClaim", back_populates="state")
    mpr_reports = relationship("MprStateReport", back_populates="state")
