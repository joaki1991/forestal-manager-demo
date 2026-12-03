from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Parcela(BaseModel):
    refcat: str
    ha_dentro: float
    pct_finca: float
    pct_parcela: float


class Capa(BaseModel):
    capa: str
    estado: Literal["ok", "vacio", "fallida"]
    motivo: str | None = None


class FincaResumen(BaseModel):
    """Elemento del listado GET /fincas."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    superficie_ha: float


class FincaOut(FincaResumen):
    """Detalle de una finca y respuesta de POST /fincas."""

    parcelas: list[Parcela] = Field(default_factory=list)
    capas: list[Capa] = Field(default_factory=list)
