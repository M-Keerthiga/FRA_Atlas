from sqlalchemy import (
    BigInteger, Column, DateTime, Float, ForeignKey, Index, JSON, Numeric, Text, func
)
from geoalchemy2 import Geometry

from .base import Base


class GisFeature(Base):
    __tablename__ = "gis_features"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    feature_type = Column(Text, nullable=False, index=True)
    # forest_cover, agriculture, settlement, water_body, lulc, road_infrastructure, elevation_sample, cfr_zone
    name = Column(Text, nullable=True)
    state_id = Column(BigInteger, ForeignKey("states.id"), nullable=True)
    district_id = Column(BigInteger, ForeignKey("districts.id"), nullable=True)
    block_id = Column(BigInteger, ForeignKey("blocks.id"), nullable=True)
    village_id = Column(BigInteger, ForeignKey("villages.id"), nullable=True)

    area_ha = Column(Numeric, nullable=True)
    elevation_m = Column(Float, nullable=True)
    properties_json = Column(JSON, nullable=True)

    geom = Column(Geometry("GEOMETRY", srid=4326, spatial_index=False), nullable=False)
    data_origin = Column(Text, nullable=False, default="official_import")
    source_id = Column(BigInteger, ForeignKey("data_sources.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("idx_gis_features_geom", "geom", postgresql_using="gist"),
    )
