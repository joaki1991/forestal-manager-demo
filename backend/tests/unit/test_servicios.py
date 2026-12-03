"""Tests unitarios del recorte y los porcentajes. Sin red ni base de datos."""

from __future__ import annotations

import pytest
from shapely import from_wkt

from app import geo
from app.catastro import ParcelaCatastro
from app.services import recortar_parcelas

# Finca sintética en EPSG:4258, orden (longitud, latitud).
WKT_FINCA = (
    "POLYGON ((-3.710 40.420, -3.700 40.420, -3.700 40.430, " "-3.710 40.430, -3.710 40.420))"
)

# Mitades este y oeste de la finca.
WKT_MITAD_OESTE = (
    "POLYGON ((-3.710 40.420, -3.705 40.420, -3.705 40.430, " "-3.710 40.430, -3.710 40.420))"
)
WKT_MITAD_ESTE = (
    "POLYGON ((-3.705 40.420, -3.700 40.420, -3.700 40.430, " "-3.705 40.430, -3.705 40.420))"
)

# Cuarto suroeste de la finca.
WKT_CUARTO = (
    "POLYGON ((-3.710 40.420, -3.705 40.420, -3.705 40.425, " "-3.710 40.425, -3.710 40.420))"
)

# Parcela contigua a la finca: comparte el borde derecho, sin superficie común.
WKT_CONTIGUA = (
    "POLYGON ((-3.700 40.420, -3.690 40.420, -3.690 40.430, " "-3.700 40.430, -3.700 40.420))"
)

# Parcela lejana, sin relación con la finca.
WKT_LEJANA = (
    "POLYGON ((-3.600 40.520, -3.590 40.520, -3.590 40.530, " "-3.600 40.530, -3.600 40.520))"
)


def _analisis() -> geo.AnalisisGeometrico:
    return geo.analizar(WKT_FINCA, "EPSG:4258")


def _parcela(refcat: str, wkt: str) -> ParcelaCatastro:
    return ParcelaCatastro(refcat=refcat, area_value_m2=0.0, geometria=from_wkt(wkt))


def _area_utm(analisis: geo.AnalisisGeometrico, wkt: str) -> float:
    return geo.transformar(from_wkt(wkt), geo.EPSG_ETRS89_GEOGRAFICO, analisis.epsg_utm).area


def _area_wgs84_en_utm(analisis: geo.AnalisisGeometrico, wkt: str) -> float:
    return geo.transformar(from_wkt(wkt), geo.EPSG_WGS84, analisis.epsg_utm).area


def test_dos_parcelas_que_cubren_la_finca_suman_cien() -> None:
    analisis = _analisis()

    parcelas = recortar_parcelas(
        analisis,
        [_parcela("A", WKT_MITAD_OESTE), _parcela("B", WKT_MITAD_ESTE)],
    )

    assert [parcela.refcat for parcela in parcelas] == ["A", "B"]
    assert sum(parcela.pct_finca for parcela in parcelas) == pytest.approx(100.0, abs=0.001)
    assert sum(parcela.ha_dentro for parcela in parcelas) == pytest.approx(
        analisis.superficie_ha, abs=0.0002
    )
    # Cada mitad está entera dentro de la finca: el 100 % de la parcela entra.
    assert all(parcela.pct_parcela == pytest.approx(100.0, abs=0.001) for parcela in parcelas)


def test_parcela_totalmente_dentro_de_la_finca() -> None:
    analisis = _analisis()

    [parcela] = recortar_parcelas(analisis, [_parcela("CUARTO", WKT_CUARTO)])

    assert parcela.pct_finca == pytest.approx(25.0, abs=0.001)
    assert parcela.pct_parcela == pytest.approx(100.0, abs=0.001)
    assert parcela.ha_dentro == pytest.approx(round(_area_utm(analisis, WKT_CUARTO) / 10_000, 4))


def test_pct_parcela_usa_la_parcela_entera_no_solo_el_recorte() -> None:
    # La finca ocupa la mitad oeste de una parcela que la duplica en anchura.
    analisis = _analisis()
    parcela_ancha = (
        "POLYGON ((-3.720 40.420, -3.700 40.420, -3.700 40.430, " "-3.720 40.430, -3.720 40.420))"
    )

    [parcela] = recortar_parcelas(analisis, [_parcela("ANCHA", parcela_ancha)])

    # La finca es justo la mitad oeste de la parcela.
    assert parcela.pct_finca == pytest.approx(100.0, abs=0.001)
    assert parcela.pct_parcela == pytest.approx(50.0, abs=0.01)


def test_parcela_que_solo_comparte_un_borde_se_excluye() -> None:
    assert recortar_parcelas(_analisis(), [_parcela("CONTIGUA", WKT_CONTIGUA)]) == []


def test_parcela_sin_solape_se_excluye() -> None:
    assert recortar_parcelas(_analisis(), [_parcela("LEJANA", WKT_LEJANA)]) == []


def test_parcela_con_hueco_conserva_el_hueco_y_no_pierde_superficie() -> None:
    analisis = _analisis()
    # La parcela cubre la finca entera con un hueco interior.
    wkt_hueco = (
        "POLYGON ((-3.710 40.420, -3.700 40.420, -3.700 40.430, "
        "-3.710 40.430, -3.710 40.420), "
        "(-3.708 40.423, -3.708 40.427, -3.706 40.427, "
        "-3.706 40.423, -3.708 40.423))"
    )
    wkt_solo_hueco = (
        "POLYGON ((-3.708 40.423, -3.708 40.427, -3.706 40.427, " "-3.706 40.423, -3.708 40.423))"
    )

    [parcela] = recortar_parcelas(analisis, [_parcela("HUECO", wkt_hueco)])

    geometria = from_wkt(parcela.geometria_wgs84)
    area_finca = _area_utm(analisis, WKT_FINCA)
    area_hueco = _area_utm(analisis, wkt_solo_hueco)

    assert geometria.geom_type == "Polygon"
    assert len(geometria.interiors) == 1
    assert parcela.pct_finca == pytest.approx(
        (area_finca - area_hueco) / area_finca * 100, abs=0.001
    )
    assert _area_wgs84_en_utm(analisis, parcela.geometria_wgs84) == pytest.approx(
        area_finca - area_hueco, rel=1e-6
    )


def test_multipoligono_conserva_todos_los_componentes() -> None:
    analisis = _analisis()
    # Dos cuartos disjuntos dentro de la finca.
    wkt_multipoligono = (
        "MULTIPOLYGON (((-3.710 40.420, -3.705 40.420, -3.705 40.425, "
        "-3.710 40.425, -3.710 40.420)), "
        "((-3.705 40.425, -3.700 40.425, -3.700 40.430, "
        "-3.705 40.430, -3.705 40.425)))"
    )

    [parcela] = recortar_parcelas(analisis, [_parcela("MULTI", wkt_multipoligono)])

    geometria = from_wkt(parcela.geometria_wgs84)
    assert geometria.geom_type == "MultiPolygon"
    assert len(geometria.geoms) == 2
    assert parcela.pct_parcela == pytest.approx(100.0, abs=0.001)
    assert parcela.pct_finca == pytest.approx(50.0, abs=0.001)
    assert _area_wgs84_en_utm(analisis, parcela.geometria_wgs84) == pytest.approx(
        _area_utm(analisis, wkt_multipoligono), rel=1e-6
    )


def test_una_parcela_mayor_que_la_finca_no_pierde_superficie() -> None:
    analisis = _analisis()
    wkt_grande = (
        "POLYGON ((-3.720 40.410, -3.690 40.410, -3.690 40.440, " "-3.720 40.440, -3.720 40.410))"
    )

    [parcela] = recortar_parcelas(analisis, [_parcela("GRANDE", wkt_grande)])

    assert parcela.pct_finca == pytest.approx(100.0, abs=0.001)
    assert parcela.ha_dentro == pytest.approx(analisis.superficie_ha, abs=0.0001)
    assert _area_wgs84_en_utm(analisis, parcela.geometria_wgs84) == pytest.approx(
        _area_utm(analisis, WKT_FINCA), rel=1e-6
    )


def test_el_orden_de_las_parcelas_es_estable() -> None:
    analisis = _analisis()

    parcelas = recortar_parcelas(
        analisis,
        [_parcela("B", WKT_MITAD_ESTE), _parcela("A", WKT_MITAD_OESTE)],
    )

    assert [parcela.refcat for parcela in parcelas] == ["A", "B"]
