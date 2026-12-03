"""Contrato de POST /fincas contra PostgreSQL real y Catastro simulado."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from sqlalchemy import func, select

from app.api import cliente_catastro
from app.db import SessionLocal
from app.main import app
from app.models import Finca

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
Handler = Callable[[httpx.Request], httpx.Response]

# Mitad oeste de la primera parcela del fixture `catastro_ok.xml`.
WKT_FINCA_4258 = (
    "POLYGON ((-3.710 40.420, -3.705 40.420, -3.705 40.425, " "-3.710 40.425, -3.710 40.420))"
)
NOMBRE = "Finca sintética de prueba"


@pytest.fixture()
def simular_catastro():
    """Sustituye el cliente HTTP del Catastro por un transporte simulado."""

    def _instalar(handler: Handler) -> None:
        cliente = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://stub")
        app.dependency_overrides[cliente_catastro] = lambda: cliente

    yield _instalar
    app.dependency_overrides.clear()


def _devuelve(nombre: str) -> Handler:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=(FIXTURES / nombre).read_bytes())

    return handler


def _filas() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Finca)) or 0


def _alta(client, **cambios):
    cuerpo = {"nombre": NOMBRE, "geometria": WKT_FINCA_4258, "crs": "EPSG:4258"}
    cuerpo.update(cambios)
    return client.post("/fincas", json=cuerpo)


def test_alta_valida_devuelve_201_y_guarda(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_ok.xml"))

    respuesta = _alta(client)

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["id"] > 0
    assert datos["nombre"] == NOMBRE
    assert datos["superficie_ha"] > 0
    assert datos["capas"] == [{"capa": "catastro", "estado": "ok", "motivo": None}]

    [parcela] = datos["parcelas"]
    assert set(parcela) == {"refcat", "ha_dentro", "pct_finca", "pct_parcela"}
    assert parcela["refcat"] == "00000A00000001"
    # La finca es la mitad de esa parcela: entra toda la finca y la mitad de la parcela.
    assert parcela["pct_finca"] == pytest.approx(100.0, abs=0.001)
    assert parcela["pct_parcela"] == pytest.approx(50.0, abs=0.01)
    assert parcela["ha_dentro"] == pytest.approx(datos["superficie_ha"], abs=0.0001)

    assert datos["geometria_wgs84"].startswith("POLYGON")
    assert datos["parcelas_recortadas"][0]["refcat"] == "00000A00000001"
    assert datos["parcelas_recortadas"][0]["geometria_wgs84"].startswith("POLYGON")

    with SessionLocal() as db:
        fila = db.get(Finca, datos["id"])
        assert fila is not None
        assert fila.nombre == NOMBRE
        assert fila.crs == "EPSG:4258"
        assert fila.geometria_wkt == WKT_FINCA_4258


def test_alta_sin_crs_devuelve_422_y_no_guarda(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_ok.xml"))

    respuesta = _alta(client, crs=None)

    assert respuesta.status_code == 422
    assert isinstance(respuesta.json()["detail"], str)
    assert "sistema de coordenadas" in respuesta.json()["detail"]
    assert _filas() == 0


def test_alta_con_geometria_invalida_no_repara(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_ok.xml"))
    dudosa = (
        "POLYGON ((578000 4456000, 578300 4456300, 578300 4456000, "
        "578000 4456300, 578000 4456000))"
    )

    respuesta = _alta(client, geometria=dudosa, crs="EPSG:23030")

    assert respuesta.status_code == 422
    detalle = respuesta.json()["detail"]
    assert isinstance(detalle, str)
    assert "no es válida" in detalle
    assert "No se repara" in detalle
    assert _filas() == 0


def test_alta_con_wkt_no_poligonal_devuelve_422(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_ok.xml"))

    respuesta = _alta(client, geometria="POINT (-3.7 40.4)")

    assert respuesta.status_code == 422
    assert "polígono" in respuesta.json()["detail"]
    assert _filas() == 0


def test_alta_con_nombre_vacio_devuelve_422(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_ok.xml"))

    respuesta = _alta(client, nombre="   ")

    assert respuesta.status_code == 422
    assert "nombre de la finca" in respuesta.json()["detail"]
    assert _filas() == 0


def test_cuerpo_json_malformado_devuelve_detail_de_texto(client) -> None:
    respuesta = client.post(
        "/fincas",
        content=b'{"nombre": ',
        headers={"Content-Type": "application/json"},
    )

    assert respuesta.status_code == 422
    assert isinstance(respuesta.json()["detail"], str)
    assert "JSON" in respuesta.json()["detail"]


def test_catastro_vacio_guarda_la_finca(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_vacio.xml"))

    respuesta = _alta(client)

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["parcelas"] == []
    assert datos["parcelas_recortadas"] == []
    assert datos["capas"] == [{"capa": "catastro", "estado": "vacio", "motivo": None}]
    assert _filas() == 1


def test_catastro_caido_guarda_la_finca_como_fallida(client, simular_catastro) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Service Unavailable")

    simular_catastro(handler)

    respuesta = _alta(client)

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["parcelas"] == []
    [capa] = datos["capas"]
    assert capa["capa"] == "catastro"
    assert capa["estado"] == "fallida"
    assert "500" in capa["motivo"]
    assert _filas() == 1


def test_catastro_truncado_guarda_la_finca_como_fallida(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_truncado.xml"))

    respuesta = _alta(client)

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["parcelas"] == []
    [capa] = datos["capas"]
    assert capa["estado"] == "fallida"
    assert "incompleta" in capa["motivo"]
    assert _filas() == 1


def test_listado_y_detalle_reflejan_el_alta(client, simular_catastro) -> None:
    simular_catastro(_devuelve("catastro_ok.xml"))
    creada = _alta(client).json()

    listado = client.get("/fincas")
    assert listado.status_code == 200
    [resumen] = listado.json()
    assert set(resumen) == {"id", "nombre", "superficie_ha", "estado_catastro"}
    assert resumen["estado_catastro"] == "ok"
    assert resumen["id"] == creada["id"]

    detalle = client.get(f"/fincas/{creada['id']}")
    assert detalle.status_code == 200
    assert detalle.json() == creada
