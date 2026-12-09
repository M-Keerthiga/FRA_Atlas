from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    Text,
    false,
    func
)
from sqlalchemy.orm import relationship

from .base import Base


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    title = Column(Text, nullable=False)
    publisher = Column(Text, nullable=True)
    source_url = Column(Text, nullable=True)
    publication_date = Column(Date, nullable=True)
    reporting_period = Column(Text, nullable=True)

    downloaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=True
    )

    notes = Column(Text, nullable=True)

    verified = Column(
        Boolean,
        nullable=False,
        server_default=false()
    )

    fra_statistics = relationship(
        "FraStatistics",
        back_populates="data_source"
    )