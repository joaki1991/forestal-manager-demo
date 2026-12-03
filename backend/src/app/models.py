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
    geometria_wgs84_wkt: Mapped[str | None] = mapped_column(Text, default=None)
    crs: Mapped[str] = mapped_column(String(20))
    superficie_ha: Mapped[float] = mapped_column(Float)
    parcelas: Mapped[list[dict]] = mapped_column(JSONB, default=list)
    parcelas_recortadas: Mapped[list[dict]] = mapped_column(JSONB, default=list)
    capas: Mapped[list[dict]] = mapped_column(JSONB, default=list)

    @property
    def geometria_wgs84(self) -> str | None:
        """WKT de la finca en EPSG:4326 para el mapa."""
        return self.geometria_wgs84_wkt

    @property
    def estado_catastro(self) -> str | None:
        """Estado de la capa del Catastro, para el listado del frontend."""
        for capa in self.capas:
            if capa.get("capa") == "catastro":
                return capa.get("estado")
        return None

    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
