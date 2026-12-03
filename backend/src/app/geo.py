"""Núcleo geoespacial de la aplicación.

Reglas que aplica este módulo:

- Sin CRS explícito no se procesa ninguna geometría.
- Las geometrías inválidas se rechazan con el motivo; nunca se reparan.
- Las superficies se calculan en ETRS89/UTM del huso correspondiente y se
  contrastan con el área geodésica sobre el elipsoide GRS80.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from pyproj import CRS, Geod, Transformer
from pyproj.exceptions import CRSError
from pyproj.transformer import TransformerGroup
from shapely import from_wkt
from shapely.errors import GEOSException
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform
from shapely.validation import explain_validity

EPSG_ETRS89_GEOGRAFICO = 4258
EPSG_WGS84 = 4326
EPSG_UTM_BASE = 25800
HUSO_MIN = 28
HUSO_MAX = 31
M2_POR_HA = 10_000.0

# Ámbito de la prueba: península, Baleares, Canarias, Ceuta y Melilla. Es un
# rectángulo envolvente deliberadamente amplio; no sustituye a una frontera.
LON_MIN, LON_MAX = -19.0, 5.0
LAT_MIN, LAT_MAX = 26.0, 44.5

_PATRON_EPSG = re.compile(r"(?i)(?:epsg\s*:\s*)?(\d{4,6})")

_GEOD = Geod(ellps="GRS80")


class ErrorGeoespacial(ValueError):
    """Entrada geoespacial inválida. El mensaje es apto para el usuario final."""


class CrsNoIndicado(ErrorGeoespacial):
    """La petición no declara el sistema de coordenadas."""


class CrsNoSoportado(ErrorGeoespacial):
    """El sistema de coordenadas no es un código EPSG utilizable."""


class GeometriaInvalida(ErrorGeoespacial):
    """El WKT no se puede leer, está vacío o la geometría no es válida."""


class GeometriaNoSoportada(ErrorGeoespacial):
    """La geometría no es un polígono ni un multipolígono."""


class FueraDeEspana(ErrorGeoespacial):
    """Las coordenadas quedan fuera del ámbito geográfico de la prueba."""


@dataclass(frozen=True)
class InformeTransformacion:
    descripcion: str
    precision_m: float | None
    usa_rejilla: bool


@dataclass(frozen=True)
class AnalisisGeometrico:
    epsg_origen: int
    huso: int
    epsg_utm: int
    geometria_utm: BaseGeometry
    geometria_etrs89: BaseGeometry
    superficie_m2_utm: float
    superficie_m2_geodesica: float
    superficie_ha: float
    diferencia_m2: float
    diferencia_relativa: float


def resolver_epsg(crs: str | None) -> int:
    """Valida el CRS declarado y devuelve su código EPSG.

    Solo se aceptan códigos EPSG explícitos (``EPSG:23030`` o ``23030``). No se
    admite un nombre suelto como ``WGS84``: sería una suposición, no un dato.
    """
    if crs is None or not str(crs).strip():
        raise CrsNoIndicado(
            "Falta el sistema de coordenadas. Indica el código EPSG de la geometría, "
            "por ejemplo «EPSG:23030»."
        )

    texto = str(crs).strip()
    coincidencia = _PATRON_EPSG.fullmatch(texto)
    if coincidencia is None:
        raise CrsNoSoportado(
            f"El sistema de coordenadas «{texto}» no es un código EPSG. "
            "Indícalo como «EPSG:23030»."
        )

    try:
        referencia = CRS.from_epsg(int(coincidencia.group(1)))
    except CRSError as exc:
        raise CrsNoSoportado(
            f"El código EPSG «{texto}» no existe o no se puede usar en esta aplicación."
        ) from exc

    if not (referencia.is_projected or referencia.is_geographic):
        raise CrsNoSoportado(
            f"El código EPSG «{texto}» no es un sistema de coordenadas horizontal."
        )

    epsg = referencia.to_epsg()
    if epsg is None:
        raise CrsNoSoportado(f"El sistema de coordenadas «{texto}» no tiene código EPSG único.")

    return epsg


def cargar_poligono(wkt: str) -> BaseGeometry:
    """Lee un WKT y valida que sea un polígono válido.

    No repara nada: si GEOS lo considera inválido, se rechaza con el motivo.
    """
    try:
        geometria = from_wkt(wkt)
    except (GEOSException, TypeError, ValueError) as exc:
        raise GeometriaInvalida(
            "No se ha podido leer la geometría: el texto WKT no es válido."
        ) from exc

    if geometria is None or geometria.is_empty:
        raise GeometriaInvalida("La geometría está vacía.")

    if geometria.geom_type not in {"Polygon", "MultiPolygon"}:
        raise GeometriaNoSoportada(
            "La geometría debe ser un polígono o un multipolígono, "
            f"no un {geometria.geom_type.lower()}."
        )

    if not geometria.is_valid:
        raise GeometriaInvalida(
            f"La geometría no es válida: {_motivo_legible(geometria)}. "
            "No se repara automáticamente porque cambiaría la superficie."
        )

    if geometria.area <= 0:
        raise GeometriaInvalida("La geometría tiene superficie nula.")

    return geometria


def _motivo_legible(geometria: BaseGeometry) -> str:
    motivo = explain_validity(geometria)
    traducciones = {
        "Self-intersection": "el límite se cruza consigo mismo",
        "Ring Self-intersection": "el límite se cruza consigo mismo",
        "Hole lies outside shell": "un hueco queda fuera del contorno",
        "Interior is disconnected": "el interior está dividido en varias partes",
        "Nested holes": "hay huecos anidados",
    }
    for prefijo, traduccion in traducciones.items():
        if motivo.startswith(prefijo):
            return f"{traduccion} ({motivo})"
    return motivo


def huso_utm(lon: float, lat: float) -> int:
    """Devuelve el huso UTM (28–31) de una coordenada en ETRS89 geográfico."""
    if not (LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX):
        raise FueraDeEspana(
            "Las coordenadas quedan fuera de España. Comprueba el CRS y que el orden "
            "sea longitud, latitud."
        )

    huso = int((lon + 180.0) // 6.0) + 1
    if not HUSO_MIN <= huso <= HUSO_MAX:
        raise FueraDeEspana(
            f"La ubicación cae en el huso UTM {huso}, fuera del ámbito de la prueba "
            f"(husos {HUSO_MIN} a {HUSO_MAX})."
        )
    return huso


def epsg_etrs89_utm(huso: int) -> int:
    if not HUSO_MIN <= huso <= HUSO_MAX:
        raise ValueError(f"Huso UTM fuera de rango: {huso}")
    return EPSG_UTM_BASE + huso


@lru_cache(maxsize=64)
def _transformador(epsg_origen: int, epsg_destino: int) -> Transformer:
    return Transformer.from_crs(epsg_origen, epsg_destino, always_xy=True)


def transformar(geometria: BaseGeometry, epsg_origen: int, epsg_destino: int) -> BaseGeometry:
    """Reproyecta una geometría entre dos CRS.

    ``always_xy=True`` fija el orden (x, y) = (longitud, latitud), también para
    EPSG:4258, cuyo orden oficial es latitud, longitud.
    """
    if epsg_origen == epsg_destino:
        return geometria
    return transform(_transformador(epsg_origen, epsg_destino).transform, geometria)


def informe_transformacion(
    epsg_origen: int, epsg_destino: int, lon: float, lat: float
) -> InformeTransformacion:
    """Describe la transformación que PROJ aplicaría en un punto concreto.

    PROJ elige la operación según la ubicación. Este informe permite dejar
    constancia de la precisión declarada y de si depende de rejillas.
    """
    grupo = TransformerGroup(
        CRS.from_epsg(epsg_origen), CRS.from_epsg(epsg_destino), always_xy=True
    )

    candidatas: list[Transformer] = []
    for transformador in grupo.transformers:
        if transformador.accuracy is None or transformador.accuracy <= 0:
            continue
        area = transformador.area_of_use
        if area is not None and not (
            area.west <= lon <= area.east and area.south <= lat <= area.north
        ):
            continue
        candidatas.append(transformador)

    if not candidatas:
        raise CrsNoSoportado(
            "No hay una transformación específica disponible para ese punto entre "
            f"EPSG:{epsg_origen} y EPSG:{epsg_destino}. No se usa una transformación "
            "de relleno."
        )

    mejor = min(candidatas, key=lambda transformador: transformador.accuracy)
    usa_rejilla = any(getattr(operacion, "grid_names", None) for operacion in mejor.operations)
    return InformeTransformacion(
        descripcion=mejor.description,
        precision_m=mejor.accuracy,
        usa_rejilla=usa_rejilla,
    )


def comprobar_ambito(geometria_etrs89: BaseGeometry) -> None:
    """Comprueba que la geometría cae dentro del ámbito geográfico de la prueba."""
    minx, miny, maxx, maxy = geometria_etrs89.bounds
    if minx < LON_MIN or maxx > LON_MAX or miny < LAT_MIN or maxy > LAT_MAX:
        raise FueraDeEspana(
            "Las coordenadas quedan fuera de España. Comprueba el CRS y que el orden "
            "sea longitud, latitud."
        )


def superficie_geodesica_m2(geometria_etrs89: BaseGeometry) -> float:
    """Área sobre el elipsoide GRS80, en metros cuadrados."""
    area, _ = _GEOD.geometry_area_perimeter(geometria_etrs89)
    return abs(area)


def analizar(wkt: str, crs: str | None) -> AnalisisGeometrico:
    """Valida una finca y calcula su superficie en el huso UTM que le corresponde.

    El huso se decide por el centroide en ETRS89 geográfico. La superficie se
    calcula en ETRS89/UTM y se contrasta con el área geodésica.
    """
    epsg_origen = resolver_epsg(crs)
    geometria = cargar_poligono(wkt)

    geometria_etrs89 = transformar(geometria, epsg_origen, EPSG_ETRS89_GEOGRAFICO)
    comprobar_ambito(geometria_etrs89)

    centroide = geometria_etrs89.centroid
    huso = huso_utm(centroide.x, centroide.y)
    epsg_utm = epsg_etrs89_utm(huso)

    geometria_utm = transformar(geometria, epsg_origen, epsg_utm)
    superficie_utm = geometria_utm.area
    superficie_geodesica = superficie_geodesica_m2(geometria_etrs89)
    diferencia = superficie_utm - superficie_geodesica

    return AnalisisGeometrico(
        epsg_origen=epsg_origen,
        huso=huso,
        epsg_utm=epsg_utm,
        geometria_utm=geometria_utm,
        geometria_etrs89=geometria_etrs89,
        superficie_m2_utm=superficie_utm,
        superficie_m2_geodesica=superficie_geodesica,
        superficie_ha=round(superficie_utm / M2_POR_HA, 4),
        diferencia_m2=diferencia,
        diferencia_relativa=abs(diferencia) / superficie_geodesica if superficie_geodesica else 0.0,
    )
