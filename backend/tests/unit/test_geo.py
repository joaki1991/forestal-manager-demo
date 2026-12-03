"""Tests unitarios del núcleo geoespacial. Sin base de datos ni red."""

import math

import pytest
from shapely.geometry import Point

from app.geo import (
    CrsNoIndicado,
    CrsNoSoportado,
    FueraDeEspana,
    GeometriaInvalida,
    GeometriaNoSoportada,
    analizar,
    cargar_poligono,
    epsg_etrs89_utm,
    huso_utm,
    informe_transformacion,
    resolver_epsg,
    transformar,
)

# Polígono de la finca «Los Pinarejos» tal como aparece en el enunciado, en ED50.
WKT_FINCA_ENUNCIADO = (
    "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, 578228.48 4456065.50, "
    "578008.48 4456065.50, 578008.48 4456265.50, 577778.48 4456265.50, "
    "577778.48 4455865.50))"
)

# Cuadrado de 100 x 100 m construido en ETRS89/UTM 30N: 10.000 m2 exactos.
WKT_CUADRADO_100M_UTM30 = (
    "POLYGON ((440000 4470000, 440100 4470000, 440100 4470100, " "440000 4470100, 440000 4470000))"
)

# Triángulo asimétrico cerca de Madrid, en EPSG:4258 con orden (longitud, latitud).
WKT_TRIANGULO_4258 = "POLYGON ((-3.710 40.420, -3.700 40.420, -3.705 40.430, -3.710 40.420))"

# El mismo triángulo con el orden invertido: (latitud, longitud).
WKT_TRIANGULO_INVERTIDO_4258 = (
    "POLYGON ((40.420 -3.710, 40.420 -3.700, 40.430 -3.705, 40.420 -3.710))"
)


def test_crs_ausente_es_rechazado() -> None:
    for valor in (None, "", "   "):
        with pytest.raises(CrsNoIndicado, match="Falta el sistema de coordenadas"):
            resolver_epsg(valor)


def test_crs_desconocido_o_no_epsg_es_rechazado() -> None:
    with pytest.raises(CrsNoSoportado, match="no es un código EPSG"):
        resolver_epsg("WGS84")
    with pytest.raises(CrsNoSoportado, match="no existe"):
        resolver_epsg("EPSG:999999")


def test_crs_epsg_valido_con_y_sin_prefijo() -> None:
    assert resolver_epsg("EPSG:23030") == 23030
    assert resolver_epsg("epsg: 23030") == 23030
    assert resolver_epsg("25830") == 25830


def test_geometria_invalida_se_rechaza_sin_reparar() -> None:
    # Finca dudosa del enunciado: el límite se cruza consigo mismo.
    wkt_lazo = (
        "POLYGON ((578000 4456000, 578300 4456300, 578300 4456000, "
        "578000 4456300, 578000 4456000))"
    )

    with pytest.raises(GeometriaInvalida) as error:
        cargar_poligono(wkt_lazo)

    assert "cruza consigo mismo" in str(error.value)
    assert "No se repara" in str(error.value)


def test_wkt_ilegible_y_geometria_vacia_se_rechazan() -> None:
    with pytest.raises(GeometriaInvalida, match="WKT no es válido"):
        cargar_poligono("esto no es wkt")
    with pytest.raises(GeometriaInvalida, match="vacía"):
        cargar_poligono("POLYGON EMPTY")


def test_geometria_no_poligonal_se_rechaza() -> None:
    with pytest.raises(GeometriaNoSoportada, match="polígono"):
        cargar_poligono("POINT (578000 4456000)")


def test_huso_utm_por_ubicacion() -> None:
    # Puntos reales, uno por huso del ámbito de la prueba.
    assert huso_utm(-16.25, 28.47) == 28  # Santa Cruz de Tenerife
    assert huso_utm(-7.55, 43.01) == 29  # Lugo
    assert huso_utm(-3.70, 40.42) == 30  # Madrid
    assert huso_utm(2.17, 41.39) == 31  # Barcelona


def test_huso_utm_fuera_de_espana() -> None:
    with pytest.raises(FueraDeEspana):
        huso_utm(2.35, 48.85)  # París
    with pytest.raises(FueraDeEspana):
        huso_utm(-3.70, 55.00)  # muy al norte


def test_epsg_utm_etrs89() -> None:
    assert epsg_etrs89_utm(28) == 25828
    assert epsg_etrs89_utm(30) == 25830
    assert epsg_etrs89_utm(31) == 25831
    with pytest.raises(ValueError):
        epsg_etrs89_utm(27)


def test_inversion_latitud_longitud_es_detectada() -> None:
    # El orden correcto se acepta y se ubica en el huso 30.
    correcto = analizar(WKT_TRIANGULO_4258, "EPSG:4258")
    assert correcto.huso == 30

    # Con latitud y longitud intercambiadas, las coordenadas caen fuera de España.
    with pytest.raises(FueraDeEspana):
        analizar(WKT_TRIANGULO_INVERTIDO_4258, "EPSG:4258")


def test_superficie_en_etrs89_utm_y_comprobacion_geodesica() -> None:
    resultado = analizar(WKT_CUADRADO_100M_UTM30, "EPSG:25830")

    assert resultado.epsg_utm == 25830
    assert resultado.superficie_m2_utm == pytest.approx(10_000.0, abs=1e-6)
    assert resultado.superficie_ha == pytest.approx(1.0)
    # UTM distorsiona la superficie como mucho ~0,2 % dentro del huso.
    assert resultado.diferencia_relativa < 0.002
    assert resultado.superficie_m2_geodesica > 0


def test_finca_del_enunciado_en_ed50() -> None:
    resultado = analizar(WKT_FINCA_ENUNCIADO, "EPSG:23030")

    assert resultado.epsg_origen == 23030
    assert resultado.huso == 30
    assert resultado.epsg_utm == 25830
    assert resultado.superficie_ha > 0
    assert resultado.diferencia_relativa < 0.002


def test_ed50_a_etrs89_aplica_desplazamiento_de_datum() -> None:
    # Esquina noroeste de la finca del enunciado, en ED50/UTM 30N.
    x, y = 577778.48, 4455865.50
    punto = Point(x, y)

    punto_utm = transformar(punto, 23030, 25830)
    desplazamiento = math.hypot(punto_utm.x - x, punto_utm.y - y)

    # El enunciado cifra el error de omitir el cambio de datum en «unos 235 m».
    assert 230.0 <= desplazamiento <= 240.0

    # La misma reproyección por dos rutas de PROJ debe coincidir al milímetro.
    via_geografico = transformar(punto, 23030, 4258)
    vuelta_utm = transformar(via_geografico, 4258, 25830)
    assert vuelta_utm.x == pytest.approx(punto_utm.x, abs=0.01)
    assert vuelta_utm.y == pytest.approx(punto_utm.y, abs=0.01)


def test_transformacion_ed50_usa_operacion_especifica_de_espana() -> None:
    # Punto interior de la finca: se reproyecta a geográfico solo para ubicar la
    # operación que PROJ aplicaría en esa zona.
    punto_etrs89 = transformar(Point(578000.0, 4456000.0), 23030, 4258)
    informe = informe_transformacion(23030, 25830, punto_etrs89.x, punto_etrs89.y)

    assert "ED50 to ETRS89" in informe.descripcion
    assert "Ballpark" not in informe.descripcion
    assert informe.usa_rejilla is False
    # Precisión que PROJ 9.4.1 declara para la operación de España peninsular.
    assert informe.precision_m is not None
    assert informe.precision_m <= 1.5


def test_geometrias_resultantes_son_utiles() -> None:
    resultado = analizar(WKT_FINCA_ENUNCIADO, "EPSG:23030")

    minx, miny, maxx, maxy = resultado.geometria_utm.bounds
    assert 100_000 < minx < maxx < 900_000
    assert 4_000_000 < miny < maxy < 4_600_000
    assert resultado.geometria_utm.is_valid
    assert -19 < resultado.geometria_etrs89.centroid.x < 5
    assert 26 < resultado.geometria_etrs89.centroid.y < 44.5
