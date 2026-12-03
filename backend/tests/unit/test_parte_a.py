"""Tests de la Parte A. Sin red: el Catastro se simula con `httpx.MockTransport`."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from app import geo, parte_a

Handler = Callable[[httpx.Request], httpx.Response]

_FINCA = geo.analizar(parte_a.WKT_LOS_PINAREJOS, parte_a.CRS_FINCA)
_MINX, _MINY, _MAXX, _MAXY = _FINCA.geometria_etrs89.bounds


def _rectangulo(lon: float, lat: float, lado: float) -> list[tuple[float, float]]:
    anillo = [
        (lon, lat),
        (lon + lado, lat),
        (lon + lado, lat + lado),
        (lon, lat + lado),
        (lon, lat),
    ]
    return anillo


def _xml(refcat: str, area: float, anillo: list[tuple[float, float]]) -> bytes:
    pares = " ".join(f"{lat:.8f} {lon:.8f}" for lon, lat in anillo)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<FeatureCollection xmlns="http://www.opengis.net/wfs/2.0" '
        'xmlns:cp="http://inspire.ec.europa.eu/schemas/cp/4.0" '
        'xmlns:gml="http://www.opengis.net/gml/3.2" '
        'numberMatched="1" numberReturned="1">'
        "<member><cp:CadastralParcel>"
        f'<cp:areaValue uom="m2">{area}</cp:areaValue>'
        "<cp:geometry><gml:MultiSurface><gml:surfaceMember><gml:Surface>"
        "<gml:patches><gml:PolygonPatch><gml:exterior><gml:LinearRing>"
        f'<gml:posList srsDimension="2">{pares}</gml:posList>'
        "</gml:LinearRing></gml:exterior></gml:PolygonPatch></gml:patches>"
        "</gml:Surface></gml:surfaceMember></gml:MultiSurface></cp:geometry>"
        f"<cp:nationalCadastralReference>{refcat}</cp:nationalCadastralReference>"
        "</cp:CadastralParcel></member></FeatureCollection>"
    ).encode()


# Parcela sintética que cubre la finca con margen: así el porcentaje de finca es 100.
_ANILLO_FINCA = [
    (_MINX - 0.002, _MINY - 0.002),
    (_MAXX + 0.002, _MINY - 0.002),
    (_MAXX + 0.002, _MAXY + 0.002),
    (_MINX - 0.002, _MAXY + 0.002),
    (_MINX - 0.002, _MINY - 0.002),
]

_OTRAS = {
    "27023A14100219": _xml("27023A14100219", 900_000, _rectangulo(-7.62, 42.93, 0.01)),
    "38043A01700438": _xml("38043A01700438", 5_000, _rectangulo(-16.60, 28.40, 0.01)),
}
_XML_FINCA = _xml("SINTETICA", 200_000, _ANILLO_FINCA)


def _respuesta(request: httpx.Request) -> httpx.Response:
    refcat = request.url.params.get("refcat")
    if refcat:
        return httpx.Response(200, content=_OTRAS[refcat])
    return httpx.Response(200, content=_XML_FINCA)


def _cliente(handler: Handler = _respuesta) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url="http://stub")


def _analisis() -> parte_a.AnalisisParteA:
    with _cliente() as cliente:
        return parte_a.calcular(cliente=cliente)


def test_json_tiene_la_estructura_exacta_del_enunciado() -> None:
    datos = parte_a.construir_json(_analisis())

    assert list(datos) == [
        "superficie_ha",
        "parcelas",
        "otras_parcelas",
        "finca_dudosa",
    ]
    assert list(datos["otras_parcelas"]) == list(parte_a.REFCATS_OTRAS)
    assert set(datos["finca_dudosa"]) == {"aceptada", "superficie_ha", "motivo"}
    assert datos["finca_dudosa"]["aceptada"] is False
    assert datos["finca_dudosa"]["superficie_ha"] is None
    assert datos["finca_dudosa"]["motivo"]
    assert all(
        list(parcela) == ["refcat", "ha_dentro", "pct_finca", "pct_parcela"]
        for parcela in datos["parcelas"]
    )
    assert all(
        set(valores) == {"superficie_calculada_m2", "superficie_catastro_m2"}
        for valores in datos["otras_parcelas"].values()
    )
    json.dumps(datos)


def test_la_superficie_de_los_pinarejos_sale_del_mismo_calculo_que_la_api() -> None:
    analisis = _analisis()
    datos = parte_a.construir_json(analisis)

    assert datos["superficie_ha"] == pytest.approx(13.6, abs=1e-9)
    assert datos["superficie_ha"] == analisis.finca.superficie_ha


def test_parcela_que_cubre_la_finca_da_cien_por_ciento() -> None:
    datos = parte_a.construir_json(_analisis())

    [parcela] = datos["parcelas"]
    assert parcela["pct_finca"] == pytest.approx(100.0, abs=0.001)
    assert parcela["pct_parcela"] < 100.0
    assert parcela["ha_dentro"] == pytest.approx(datos["superficie_ha"], abs=0.0001)


def test_otras_parcelas_comparan_area_value_y_usan_su_huso() -> None:
    analisis = _analisis()
    datos = parte_a.construir_json(analisis)
    por_refcat = {otra.refcat: otra for otra in analisis.otras}

    assert por_refcat["27023A14100219"].epsg_utm == 25829  # Lugo
    assert por_refcat["38043A01700438"].epsg_utm == 25828  # Tenerife
    otras = datos["otras_parcelas"]
    assert otras["27023A14100219"]["superficie_catastro_m2"] == 900_000.0
    assert otras["38043A01700438"]["superficie_catastro_m2"] == 5_000.0
    assert otras["27023A14100219"]["superficie_calculada_m2"] > 0
    assert otras["38043A01700438"]["superficie_calculada_m2"] > 0


def test_la_finca_dudosa_se_rechaza_con_y_sin_crs() -> None:
    analisis = _analisis()

    assert "no es válida" in analisis.motivo_dudosa
    assert "No se repara" in analisis.motivo_dudosa
    assert "Falta el sistema de coordenadas" in analisis.motivo_sin_crs


def test_catastro_caido_no_escribe_resultados_parciales(tmp_path: Path) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Service Unavailable")

    with pytest.raises(parte_a.ErrorParteA, match="Los Pinarejos"):
        with _cliente(handler) as cliente:
            parte_a.calcular(cliente=cliente)

    with _cliente(handler) as cliente:
        assert parte_a.ejecutar(tmp_path, cliente=cliente) == 1

    assert list(tmp_path.iterdir()) == []


def test_fallo_al_consultar_una_referencia_aborta_el_conjunto(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("refcat"):
            return httpx.Response(500, text="Service Unavailable")
        return httpx.Response(200, content=_XML_FINCA)

    with _cliente(handler) as cliente:
        with pytest.raises(parte_a.ErrorParteA, match="27023A14100219"):
            parte_a.calcular(cliente=cliente)

        assert parte_a.ejecutar(tmp_path, cliente=cliente) == 1

    assert not (tmp_path / "resultados.json").exists()
    assert not (tmp_path / "RESULTADOS.md").exists()


def test_escribe_json_valido_y_markdown_con_las_comprobaciones(tmp_path: Path) -> None:
    analisis = _analisis()

    ruta_json, ruta_md = parte_a.escribir(analisis, tmp_path)

    datos = json.loads(ruta_json.read_text(encoding="utf-8"))
    assert datos == parte_a.construir_json(analisis)

    markdown = ruta_md.read_text(encoding="utf-8")
    assert "EPSG:23030" in markdown
    assert "EPSG:4258" in markdown
    assert "ETRS89" in markdown
    assert "Comprobación de las sumas" in markdown
    assert "Finca dudosa" in markdown
    assert "no se fuerza" in markdown
    assert "100,0000" in markdown


def test_ejecutar_con_datos_correctos_devuelve_cero(tmp_path: Path) -> None:
    with _cliente() as cliente:
        assert parte_a.ejecutar(tmp_path, cliente=cliente) == 0

    assert (tmp_path / "resultados.json").is_file()
    assert (tmp_path / "RESULTADOS.md").is_file()
