from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Parcela(BaseModel):
    refcat: str
    ha_dentro: float
    pct_finca: float
    pct_parcela: float


class ParcelaRecortada(BaseModel):
    """Parte de una parcela dentro de la finca, para dibujarla en el mapa.

    La geometría va en EPSG:4326 (WGS84) con orden (longitud, latitud), el mismo
    que espera Leaflet. No se usa para calcular superficies.
    """

    refcat: str
    geometria_wgs84: str


class Capa(BaseModel):
    capa: str
    estado: Literal["ok", "vacio", "fallida"]
    motivo: str | None = None


class FincaCreate(BaseModel):
    """Cuerpo de POST /fincas."""

    nombre: str = Field(min_length=1, max_length=200)
    geometria: str = Field(min_length=1, max_length=100_000)
    crs: str | None = None

    @field_validator("nombre")
    @classmethod
    def _limpiar_nombre(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El nombre de la finca no puede estar vacío.")
        return limpio


class FincaResumen(BaseModel):
    """Elemento del listado GET /fincas."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    superficie_ha: float
    estado_catastro: Literal["ok", "vacio", "fallida"] | None = None


class FincaOut(FincaResumen):
    """Detalle de una finca y respuesta de POST /fincas."""

    parcelas: list[Parcela] = Field(default_factory=list)
    capas: list[Capa] = Field(default_factory=list)
    geometria_wgs84: str | None = None
    parcelas_recortadas: list[ParcelaRecortada] = Field(default_factory=list)
