"""Cliente del servicio WFS del Catastro.

Este módulo no conoce FastAPI ni SQLAlchemy. Devuelve las parcelas con la
geometría en EPSG:4258 y orden (longitud, latitud), que es el orden interno de
Shapely. La inversión de latitud/longitud ocurre únicamente en la frontera con el
Catastro: al construir el bbox que se envía y al leer cada ``gml:posList``.

El servicio responde casi siempre HTTP 200, incluso cuando falla, así que el
estado se decide por el contenido XML y no por el código de estado.
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Literal

import httpx
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.validation import explain_validity

from app.config import settings

TIMEOUT_S = 10.0
SIN_REGISTROS = "no records founded"
MAX_MOTIVO = 200

EstadoCatastro = Literal["ok", "vacio", "fallida"]


class ErrorRespuestaCatastro(Exception):
    """Respuesta incompleta o inválida. Se traduce a una capa ``fallida``."""


@dataclass(frozen=True)
class ParcelaCatastro:
    """Parcela leída del Catastro, con geometría en EPSG:4258 y orden (lon, lat)."""

    refcat: str
    area_value_m2: float
    geometria: BaseGeometry


@dataclass(frozen=True)
class RespuestaCatastro:
    """Resultado de una consulta al Catastro, con los tres estados posibles."""

    estado: EstadoCatastro
    parcelas: tuple[ParcelaCatastro, ...]
    motivo: str | None = None


def consultar_por_bbox(
    geometria_etrs89: BaseGeometry,
    *,
    cliente: httpx.Client | None = None,
    url: str | None = None,
) -> RespuestaCatastro:
    """Consulta las parcelas que tocan el rectángulo de una finca.

    ``geometria_etrs89`` debe estar en EPSG:4258 con orden (lon, lat). El ``bbox``
    se envía en el orden latitud/longitud que exige el Catastro.
    """
    minx, miny, maxx, maxy = geometria_etrs89.bounds
    parametros = {
        "service": "wfs",
        "version": "2",
        "request": "getfeature",
        "typenames": "cp:CadastralParcel",
        "srsname": "EPSG::4258",
        "bbox": f"{miny},{minx},{maxy},{maxx}",
    }
    return _consultar(parametros, cliente=cliente, url=url)


def consultar_por_refcat(
    refcat: str,
    *,
    cliente: httpx.Client | None = None,
    url: str | None = None,
) -> RespuestaCatastro:
    """Consulta una parcela concreta por su referencia catastral."""
    parametros = {
        "service": "wfs",
        "version": "2",
        "request": "getfeature",
        "STOREDQUERIE_ID": "GetParcel",
        "srsname": "EPSG::4258",
        "refcat": refcat,
    }
    return _consultar(parametros, cliente=cliente, url=url)


def interpretar_respuesta(contenido: bytes, codigo_http: int) -> RespuestaCatastro:
    """Clasifica una respuesta del Catastro como ``ok``, ``vacio`` o ``fallida``.

    No se acepta ningún resultado parcial: si una sola parcela está incompleta o
    tiene una geometría inválida, la respuesta completa pasa a ``fallida``.
    """
    if codigo_http != 200:
        return _fallida(f"El Catastro respondió con un código HTTP {codigo_http}.")

    try:
        raiz = ET.fromstring(contenido)
    except ET.ParseError:
        return _fallida("La respuesta del Catastro no es un XML válido.")

    if _es_exception_report(raiz):
        texto = _texto(raiz)
        if SIN_REGISTROS in texto.lower():
            return _vacia()
        detalle = _recortar(texto) or "sin detalle"
        return _fallida(f"El Catastro devolvió un error: {detalle}")

    if _nombre_local(raiz.tag) != "FeatureCollection":
        return _fallida("La respuesta del Catastro no contiene una colección de parcelas.")

    motivo_recuentos = _motivo_recuentos(raiz)
    if motivo_recuentos is not None:
        return _fallida(motivo_recuentos)

    parcelas: list[ParcelaCatastro] = []
    for elemento in raiz.iter():
        if _nombre_local(elemento.tag) != "CadastralParcel":
            continue
        try:
            parcelas.append(_leer_parcela(elemento))
        except ErrorRespuestaCatastro as error:
            return _fallida(str(error))

    if not parcelas:
        return _vacia()

    return RespuestaCatastro(estado="ok", parcelas=tuple(parcelas), motivo=None)


def _consultar(
    parametros: dict[str, str],
    *,
    cliente: httpx.Client | None,
    url: str | None,
) -> RespuestaCatastro:
    destino = url or settings.catastro_wfs_url
    try:
        if cliente is None:
            with httpx.Client(timeout=TIMEOUT_S) as propio:
                respuesta = propio.get(destino, params=parametros)
        else:
            respuesta = cliente.get(destino, params=parametros)
    except httpx.TimeoutException:
        return _fallida("El Catastro no respondió a tiempo.")
    except httpx.HTTPError:
        return _fallida("No se pudo conectar con el Catastro.")
    return interpretar_respuesta(respuesta.content, respuesta.status_code)


def _leer_parcela(elemento: ET.Element) -> ParcelaCatastro:
    refcat = _texto(_primer_descendiente(elemento, "nationalCadastralReference"))
    if not refcat:
        raise ErrorRespuestaCatastro("Una parcela del Catastro no tiene referencia catastral.")

    area_elemento = _primer_descendiente(elemento, "areaValue")
    if area_elemento is None:
        raise ErrorRespuestaCatastro(f"La parcela {refcat} no declara su superficie.")

    unidad = area_elemento.get("uom")
    if unidad not in (None, "m2"):
        raise ErrorRespuestaCatastro(
            f"La parcela {refcat} declara la superficie en «{unidad}», no en metros cuadrados."
        )

    try:
        area = float(_texto(area_elemento))
    except ValueError as error:
        raise ErrorRespuestaCatastro(
            f"La parcela {refcat} tiene una superficie que no es un número."
        ) from error

    if not math.isfinite(area) or area <= 0:
        raise ErrorRespuestaCatastro(f"La parcela {refcat} tiene una superficie no válida.")

    return ParcelaCatastro(
        refcat=refcat,
        area_value_m2=area,
        geometria=_leer_geometria(elemento, refcat),
    )


def _leer_geometria(elemento: ET.Element, refcat: str) -> BaseGeometry:
    parches = [e for e in elemento.iter() if _nombre_local(e.tag) == "PolygonPatch"]
    if not parches:
        parches = [
            e
            for e in elemento.iter()
            if _nombre_local(e.tag) == "Polygon" and _primer_descendiente(e, "posList") is not None
        ]
    if not parches:
        raise ErrorRespuestaCatastro(f"La parcela {refcat} no tiene geometría.")

    poligonos = [_leer_poligono(parche, refcat) for parche in parches]
    geometria: BaseGeometry = poligonos[0] if len(poligonos) == 1 else MultiPolygon(poligonos)

    if geometria.is_empty or not geometria.is_valid:
        raise ErrorRespuestaCatastro(
            f"La geometría de la parcela {refcat} no es válida: "
            f"{_recortar(explain_validity(geometria))}. No se repara."
        )
    return geometria


def _leer_poligono(parche: ET.Element, refcat: str) -> Polygon:
    exteriores = _hijos_directos(parche, "exterior")
    if len(exteriores) != 1:
        raise ErrorRespuestaCatastro(f"La parcela {refcat} no tiene un contorno exterior único.")

    contorno = _leer_anillo(exteriores[0], refcat)
    huecos = [_leer_anillo(hueco, refcat) for hueco in _hijos_directos(parche, "interior")]
    poligono = Polygon(contorno, huecos)

    if poligono.is_empty or not poligono.is_valid or poligono.area <= 0:
        raise ErrorRespuestaCatastro(
            f"La geometría de la parcela {refcat} no es válida: "
            f"{_recortar(explain_validity(poligono))}. No se repara."
        )
    return poligono


def _leer_anillo(contenedor: ET.Element, refcat: str) -> list[tuple[float, float]]:
    poslist = _primer_descendiente(contenedor, "posList")
    if poslist is None or not _texto(poslist):
        raise ErrorRespuestaCatastro(f"La parcela {refcat} tiene un anillo sin coordenadas.")

    dimension = poslist.get("srsDimension")
    if dimension not in (None, "2"):
        raise ErrorRespuestaCatastro(
            f"La parcela {refcat} usa coordenadas de dimensión {dimension}; "
            "solo se admiten pares latitud/longitud."
        )

    try:
        valores = [float(valor) for valor in _texto(poslist).split()]
    except ValueError as error:
        raise ErrorRespuestaCatastro(
            f"La parcela {refcat} tiene coordenadas que no son números."
        ) from error

    if len(valores) < 6 or len(valores) % 2:
        raise ErrorRespuestaCatastro(
            f"La parcela {refcat} no tiene pares latitud/longitud suficientes."
        )

    # El Catastro envía (lat, lon); Shapely y el resto del proyecto usan (lon, lat).
    return [(valores[i + 1], valores[i]) for i in range(0, len(valores), 2)]


def _motivo_recuentos(raiz: ET.Element) -> str | None:
    """Detecta respuestas truncadas comparando los recuentos declarados.

    El WFS publica ``numberMatched`` y ``numberReturned``. Si ambos están y no
    coinciden, la respuesta está incompleta. Si falta alguno, no se puede
    comprobar y se mantiene el comportamiento normal.
    """
    matched = raiz.get("numberMatched")
    returned = raiz.get("numberReturned")
    if matched is None or returned is None:
        return None

    try:
        esperadas = int(matched)
        recibidas = int(returned)
    except ValueError:
        return "La respuesta del Catastro tiene un recuento de parcelas no válido."

    if esperadas == recibidas:
        return None

    return (
        "El Catastro ha devuelto una respuesta incompleta: "
        f"esperaba {esperadas} parcelas y ha entregado {recibidas}."
    )


def _es_exception_report(raiz: ET.Element) -> bool:
    return any(_nombre_local(elemento.tag) == "ExceptionReport" for elemento in raiz.iter())


def _primer_descendiente(elemento: ET.Element, nombre: str) -> ET.Element | None:
    for descendiente in elemento.iter():
        if _nombre_local(descendiente.tag) == nombre:
            return descendiente
    return None


def _hijos_directos(elemento: ET.Element, nombre: str) -> list[ET.Element]:
    return [hijo for hijo in elemento if _nombre_local(hijo.tag) == nombre]


def _nombre_local(etiqueta: str) -> str:
    return etiqueta.rsplit("}", 1)[-1]


def _texto(elemento: ET.Element | None) -> str:
    if elemento is None:
        return ""
    return " ".join("".join(elemento.itertext()).split())


def _recortar(texto: str) -> str:
    return texto if len(texto) <= MAX_MOTIVO else texto[: MAX_MOTIVO - 1] + "…"


def _vacia() -> RespuestaCatastro:
    return RespuestaCatastro(estado="vacio", parcelas=(), motivo=None)


def _fallida(motivo: str) -> RespuestaCatastro:
    return RespuestaCatastro(estado="fallida", parcelas=(), motivo=motivo)
