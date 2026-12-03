"""Análisis de fincas y alta con persistencia.

La lógica geoespacial vive en ``geo`` y el acceso al Catastro en ``catastro``.
Este módulo solo compone ambas piezas: recorta las parcelas contra el polígono
exacto de la finca, calcula los porcentajes y guarda el resultado.

``analizar_finca`` no toca la base de datos, de modo que la Parte A puede
reutilizarlo sin duplicar el cálculo.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import httpx
from shapely.geometry import Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from sqlalchemy.orm import Session

from app import catastro, geo
from app.models import Finca
from app.schemas import FincaCreate

CAPA_CATASTRO = "catastro"
DECIMALES = 4
PORCENTAJE_TOTAL = 100.0


@dataclass(frozen=True)
class ParcelaAnalizada:
    """Parte de una parcela dentro de la finca, ya redondeada."""

    refcat: str
    area_comun_m2: float
    ha_dentro: float
    pct_finca: float
    pct_parcela: float
    geometria_wgs84: str


@dataclass(frozen=True)
class CapaAnalisis:
    estado: catastro.EstadoCatastro
    motivo: str | None = None


@dataclass(frozen=True)
class ResultadoAnalisis:
    epsg_origen: int
    superficie_ha: float
    parcelas: tuple[ParcelaAnalizada, ...]
    capa: CapaAnalisis
    geometria_wgs84: str
    analisis_geometrico: geo.AnalisisGeometrico


def analizar_finca(
    wkt: str,
    crs: str | None,
    *,
    cliente: httpx.Client | None = None,
) -> ResultadoAnalisis:
    """Valida la finca, consulta el Catastro y calcula el análisis completo.

    Un fallo del Catastro no impide el análisis: se devuelve la finca con la capa
    en estado ``fallida`` o ``vacio`` y sin parcelas. Solo un problema de la
    propia finca (CRS o geometría) lanza una excepción.
    """
    analisis = geo.analizar(wkt, crs)
    respuesta = catastro.consultar_por_bbox(analisis.geometria_etrs89, cliente=cliente)

    geometria_wgs84 = geo.transformar(
        analisis.geometria_etrs89, geo.EPSG_ETRS89_GEOGRAFICO, geo.EPSG_WGS84
    ).wkt

    if respuesta.estado != "ok":
        return ResultadoAnalisis(
            epsg_origen=analisis.epsg_origen,
            superficie_ha=analisis.superficie_ha,
            parcelas=(),
            capa=CapaAnalisis(estado=respuesta.estado, motivo=respuesta.motivo),
            geometria_wgs84=geometria_wgs84,
            analisis_geometrico=analisis,
        )

    return ResultadoAnalisis(
        epsg_origen=analisis.epsg_origen,
        superficie_ha=analisis.superficie_ha,
        parcelas=tuple(recortar_parcelas(analisis, respuesta.parcelas)),
        capa=CapaAnalisis(estado="ok"),
        geometria_wgs84=geometria_wgs84,
        analisis_geometrico=analisis,
    )


def recortar_parcelas(
    analisis: geo.AnalisisGeometrico,
    parcelas: Sequence[catastro.ParcelaCatastro],
) -> list[ParcelaAnalizada]:
    """Interseca cada parcela con la finca y calcula sus superficies.

    El recorte se hace en EPSG:4258, el CRS común de la finca y del Catastro, y
    solo después se reproyecta la parte común al UTM de la finca para medirla.
    Recortar en UTM obligaría a proyectar por separado polígonos que comparten
    bordes y dejaría rendijas de uno o dos metros cuadrados entre ellos.

    Una parcela que solo comparte un borde o un vértice no ocupa superficie y se
    descarta.
    """
    area_finca = analisis.geometria_utm.area
    resultado: list[ParcelaAnalizada] = []

    for parcela in parcelas:
        parcela_utm = geo.transformar(
            parcela.geometria, geo.EPSG_ETRS89_GEOGRAFICO, analisis.epsg_utm
        )
        area_parcela = parcela_utm.area
        if area_parcela <= 0:
            continue

        comun = _parte_poligonal(analisis.geometria_etrs89.intersection(parcela.geometria))
        if comun is None:
            continue

        area_comun = geo.transformar(comun, geo.EPSG_ETRS89_GEOGRAFICO, analisis.epsg_utm).area
        if area_comun <= 0:
            continue

        resultado.append(
            ParcelaAnalizada(
                refcat=parcela.refcat,
                area_comun_m2=area_comun,
                ha_dentro=round(area_comun / geo.M2_POR_HA, DECIMALES),
                pct_finca=round(area_comun / area_finca * PORCENTAJE_TOTAL, DECIMALES),
                pct_parcela=round(area_comun / area_parcela * PORCENTAJE_TOTAL, DECIMALES),
                geometria_wgs84=geo.transformar(
                    comun, geo.EPSG_ETRS89_GEOGRAFICO, geo.EPSG_WGS84
                ).wkt,
            )
        )

    return sorted(resultado, key=lambda parcela: parcela.refcat)


def _parte_poligonal(geometria: BaseGeometry) -> BaseGeometry | None:
    """Extrae la parte con superficie de una intersección.

    La intersección de dos polígonos puede ser una ``GeometryCollection`` con
    líneas o puntos además de polígonos. Se conservan solo los componentes
    poligonales —con sus huecos— y se consolidan con ``unary_union`` para evitar
    multipolígonos inválidos. No se modifica ninguna geometría de entrada ni se
    pierde superficie.
    """
    partes: list[Polygon] = []
    _recoger_poligonos(geometria, partes)

    if not partes:
        return None
    if len(partes) == 1:
        return partes[0]
    consolidada = unary_union(partes)
    return consolidada if consolidada.area > 0 else None


def _recoger_poligonos(geometria: BaseGeometry, partes: list[Polygon]) -> None:
    if geometria.geom_type == "Polygon":
        partes.append(geometria)
    elif geometria.geom_type in {"MultiPolygon", "GeometryCollection"}:
        for componente in geometria.geoms:
            _recoger_poligonos(componente, partes)


def crear_finca(
    db: Session,
    datos: FincaCreate,
    *,
    cliente: httpx.Client | None = None,
) -> Finca:
    """Analiza una finca y la guarda aunque el Catastro haya fallado."""
    resultado = analizar_finca(datos.geometria, datos.crs, cliente=cliente)

    finca = Finca(
        nombre=datos.nombre,
        geometria_wkt=datos.geometria,
        geometria_wgs84_wkt=resultado.geometria_wgs84,
        crs=f"EPSG:{resultado.epsg_origen}",
        superficie_ha=resultado.superficie_ha,
        parcelas=[
            {
                "refcat": parcela.refcat,
                "ha_dentro": parcela.ha_dentro,
                "pct_finca": parcela.pct_finca,
                "pct_parcela": parcela.pct_parcela,
            }
            for parcela in resultado.parcelas
        ],
        parcelas_recortadas=[
            {"refcat": parcela.refcat, "geometria_wgs84": parcela.geometria_wgs84}
            for parcela in resultado.parcelas
        ],
        capas=[
            {
                "capa": CAPA_CATASTRO,
                "estado": resultado.capa.estado,
                "motivo": resultado.capa.motivo,
            }
        ],
    )

    db.add(finca)
    db.commit()
    db.refresh(finca)
    return finca
