"""Tests unitarios del cliente del Catastro. Sin red ni base de datos."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from shapely.geometry import Polygon

from app.catastro import consultar_por_bbox, consultar_por_refcat, interpretar_respuesta

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
Handler = Callable[[httpx.Request], httpx.Response]


def _fixture(nombre: str) -> bytes:
    return (FIXTURES / nombre).read_bytes()


def _cliente(handler: Handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url="http://stub")


def _cuadrado() -> Polygon:
    return Polygon([(-3.71, 40.42), (-3.70, 40.42), (-3.70, 40.43), (-3.71, 40.43)])


def _xml_parcela(
    *,
    refcat: str = "00000A00000009",
    area: str = "1000",
    poslist: str = "40.420 -3.710 40.420 -3.700 40.425 -3.700 40.425 -3.710 40.420 -3.710",
    dimension: str = "2",
    uom: str = "m2",
) -> bytes:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<FeatureCollection xmlns="http://www.opengis.net/wfs/2.0" '
        'xmlns:cp="http://inspire.ec.europa.eu/schemas/cp/4.0" '
        'xmlns:gml="http://www.opengis.net/gml/3.2">'
        "<member><cp:CadastralParcel>"
        f'<cp:areaValue uom="{uom}">{area}</cp:areaValue>'
        "<cp:geometry><gml:MultiSurface><gml:surfaceMember><gml:Surface>"
        "<gml:patches><gml:PolygonPatch><gml:exterior><gml:LinearRing>"
        f'<gml:posList srsDimension="{dimension}">{poslist}</gml:posList>'
        "</gml:LinearRing></gml:exterior></gml:PolygonPatch></gml:patches>"
        "</gml:Surface></gml:surfaceMember></gml:MultiSurface></cp:geometry>"
        f"<cp:nationalCadastralReference>{refcat}</cp:nationalCadastralReference>"
        "</cp:CadastralParcel></member></FeatureCollection>"
    ).encode()


def test_bbox_se_envia_en_orden_latitud_longitud() -> None:
    peticiones: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        peticiones.append(request)
        return httpx.Response(200, content=_fixture("catastro_vacio.xml"))

    with _cliente(handler) as cliente:
        respuesta = consultar_por_bbox(_cuadrado(), cliente=cliente, url="http://stub/wfs")

    assert respuesta.estado == "vacio"
    assert len(peticiones) == 1
    parametros = peticiones[0].url.params
    # (lon_min, lat_min, lon_max, lat_max) -> (lat_min, lon_min, lat_max, lon_max)
    assert parametros["bbox"] == "40.42,-3.71,40.43,-3.7"
    assert parametros["srsname"] == "EPSG::4258"
    assert parametros["typenames"] == "cp:CadastralParcel"


def test_poslist_se_invierte_a_longitud_latitud() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_ok.xml"), 200)

    assert respuesta.estado == "ok"
    minx, miny, maxx, maxy = respuesta.parcelas[0].geometria.bounds
    # Si no se invirtiera, x valdria ~40 y e y ~-3.7.
    assert minx == pytest.approx(-3.710)
    assert maxx == pytest.approx(-3.700)
    assert miny == pytest.approx(40.420)
    assert maxy == pytest.approx(40.425)


def test_varias_parcelas_se_interpretan_todas() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_ok.xml"), 200)

    assert respuesta.estado == "ok"
    assert respuesta.motivo is None
    assert [p.refcat for p in respuesta.parcelas] == [
        "00000A00000001",
        "00000A00000002",
        "00000A00000003",
    ]
    assert [p.area_value_m2 for p in respuesta.parcelas] == pytest.approx([1851.0, 2500.5, 1234.56])
    assert respuesta.parcelas[0].geometria.geom_type == "Polygon"
    assert len(respuesta.parcelas[1].geometria.interiors) == 1
    assert respuesta.parcelas[2].geometria.geom_type == "MultiPolygon"
    assert len(respuesta.parcelas[2].geometria.geoms) == 2


def test_featurecollection_vacia_es_vacio() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_featurecollection_vacia.xml"), 200)

    assert respuesta.estado == "vacio"
    assert respuesta.parcelas == ()
    assert respuesta.motivo is None


def test_respuesta_truncada_es_fallida() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_truncado.xml"), 200)

    assert respuesta.estado == "fallida"
    assert respuesta.parcelas == ()
    assert respuesta.motivo is not None
    assert "respuesta incompleta" in respuesta.motivo
    assert "esperaba 2" in respuesta.motivo
    assert "ha entregado 1" in respuesta.motivo


def test_sin_recuentos_se_mantiene_el_comportamiento() -> None:
    respuesta = interpretar_respuesta(_xml_parcela(), 200)

    assert respuesta.estado == "ok"
    assert len(respuesta.parcelas) == 1


def test_exceptionreport_sin_registros_es_vacio() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_vacio.xml"), 200)

    assert respuesta.estado == "vacio"
    assert respuesta.parcelas == ()


def test_exceptionreport_distinto_es_fallida() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_error.xml"), 200)

    assert respuesta.estado == "fallida"
    assert respuesta.parcelas == ()
    assert respuesta.motivo is not None
    assert "Servicio temporalmente no disponible" in respuesta.motivo


def test_http_no_200_es_fallida() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, content=_fixture("catastro_ok.xml"))

    with _cliente(handler) as cliente:
        respuesta = consultar_por_bbox(_cuadrado(), cliente=cliente, url="http://stub/wfs")

    assert respuesta.estado == "fallida"
    assert respuesta.motivo is not None
    assert "500" in respuesta.motivo


def test_xml_malformado_es_fallida() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_malformado.xml"), 200)

    assert respuesta.estado == "fallida"
    assert respuesta.parcelas == ()
    assert respuesta.motivo is not None
    assert "XML" in respuesta.motivo


def test_respuesta_no_xml_es_fallida() -> None:
    respuesta = interpretar_respuesta(b"Service Unavailable", 200)

    assert respuesta.estado == "fallida"
    assert respuesta.motivo is not None
    assert "XML" in respuesta.motivo


def test_timeout_es_fallida() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("agotado", request=request)

    with _cliente(handler) as cliente:
        respuesta = consultar_por_bbox(_cuadrado(), cliente=cliente, url="http://stub/wfs")

    assert respuesta.estado == "fallida"
    assert respuesta.motivo is not None
    assert "tiempo" in respuesta.motivo


def test_error_de_conexion_es_fallida() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sin conexion", request=request)

    with _cliente(handler) as cliente:
        respuesta = consultar_por_bbox(_cuadrado(), cliente=cliente, url="http://stub/wfs")

    assert respuesta.estado == "fallida"
    assert respuesta.motivo is not None
    assert "conectar" in respuesta.motivo


def test_consulta_por_refcat_usa_storedquerie() -> None:
    peticiones: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        peticiones.append(request)
        return httpx.Response(200, content=_fixture("catastro_ok.xml"))

    with _cliente(handler) as cliente:
        respuesta = consultar_por_refcat("27023A14100219", cliente=cliente, url="http://stub/wfs")

    assert respuesta.estado == "ok"
    parametros = peticiones[0].url.params
    assert parametros["STOREDQUERIE_ID"] == "GetParcel"
    assert parametros["refcat"] == "27023A14100219"
    assert parametros["srsname"] == "EPSG::4258"
    assert parametros.get("bbox") is None


def test_parcela_incompleta_deja_la_respuesta_en_fallida() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_incompleto.xml"), 200)

    assert respuesta.estado == "fallida"
    assert respuesta.parcelas == ()
    assert respuesta.motivo is not None
    assert "geometría" in respuesta.motivo


def test_geometria_invalida_deja_la_respuesta_en_fallida() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_geometria_invalida.xml"), 200)

    assert respuesta.estado == "fallida"
    assert respuesta.parcelas == ()
    assert respuesta.motivo is not None
    assert "no es válida" in respuesta.motivo
    assert "No se repara" in respuesta.motivo


def test_los_namespaces_no_dependen_del_prefijo() -> None:
    respuesta = interpretar_respuesta(_fixture("catastro_prefijos.xml"), 200)

    assert respuesta.estado == "ok"
    assert len(respuesta.parcelas) == 1
    assert respuesta.parcelas[0].refcat == "00000A00000009"
    assert respuesta.parcelas[0].area_value_m2 == pytest.approx(1600.25)
    assert respuesta.parcelas[0].geometria.bounds == pytest.approx((-3.720, 40.410, -3.710, 40.420))


def test_poslist_de_dimension_3_es_fallida() -> None:
    contenido = _xml_parcela(
        poslist="40.420 -3.710 0 40.420 -3.700 0 40.425 -3.700 0 40.420 -3.710 0",
        dimension="3",
    )

    respuesta = interpretar_respuesta(contenido, 200)

    assert respuesta.estado == "fallida"
    assert respuesta.motivo is not None
    assert "dimensión 3" in respuesta.motivo


def test_area_no_numerica_es_fallida() -> None:
    respuesta = interpretar_respuesta(_xml_parcela(area="no-es-un-numero"), 200)

    assert respuesta.estado == "fallida"
    assert respuesta.motivo is not None
    assert "no es un número" in respuesta.motivo


def test_unidad_de_superficie_distinta_de_m2_es_fallida() -> None:
    respuesta = interpretar_respuesta(_xml_parcela(uom="km2"), 200)

    assert respuesta.estado == "fallida"
    assert respuesta.motivo is not None
    assert "metros cuadrados" in respuesta.motivo
