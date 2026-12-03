from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Finca(Base):
    __tablename__ = "fincas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    geometria_wkt: Mapped[str] = mapped_column(Text)
    crs: Mapped[str] = mapped_column(String(20))
    superficie_ha: Mapped[float] = mapped_column(Float)
    parcelas: Mapped[list[dict]] = mapped_column(JSONB, default=list)
    capas: Mapped[list[dict]] = mapped_column(JSONB, default=list)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
