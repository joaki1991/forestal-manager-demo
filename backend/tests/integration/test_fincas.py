"""Contrato de los endpoints de lectura contra PostgreSQL real.

La geometría y la superficie son datos sintéticos de test, no del Catastro.
"""

import pytest

from app.db import SessionLocal
from app.models import Finca

WKT_SINTETICO = (
    "POLYGON ((578000 4456000, 578100 4456000, 578100 4456100, " "578000 4456100, 578000 4456000))"
)


def _insertar_finca(
    nombre: str = "Finca sintética de prueba",
    capas: list[dict] | None = None,
) -> int:
    with SessionLocal() as db:
        finca = Finca(
            nombre=nombre,
            geometria_wkt=WKT_SINTETICO,
            crs="EPSG:23030",
            superficie_ha=1.0,
            parcelas=[],
            capas=capas
            if capas is not None
            else [{"capa": "catastro", "estado": "ok", "motivo": None}],
        )
        db.add(finca)
        db.commit()
        return finca.id


def test_listado_vacio(client) -> None:
    respuesta = client.get("/fincas")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listado_devuelve_los_campos_del_contrato_y_el_estado(client) -> None:
    _insertar_finca()

    respuesta = client.get("/fincas")

    assert respuesta.status_code == 200
    [finca] = respuesta.json()
    assert set(finca) == {"id", "nombre", "superficie_ha", "estado_catastro"}
    assert finca["estado_catastro"] == "ok"


@pytest.mark.parametrize("estado", ["ok", "vacio", "fallida"])
def test_listado_expone_el_estado_de_catastro(client, estado: str) -> None:
    _insertar_finca(
        capas=[
            {
                "capa": "catastro",
                "estado": estado,
                "motivo": None if estado == "ok" else "Motivo de prueba",
            }
        ]
    )

    [finca] = client.get("/fincas").json()

    assert finca["estado_catastro"] == estado


def test_cors_permite_el_origen_del_frontend(client) -> None:
    respuesta = client.get("/fincas", headers={"Origin": "http://localhost:5173"})

    assert respuesta.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_rechaza_un_origen_desconocido(client) -> None:
    respuesta = client.get("/fincas", headers={"Origin": "http://ejemplo-invalido.test"})

    assert "access-control-allow-origin" not in respuesta.headers


def test_detalle_de_finca_existente(client) -> None:
    finca_id = _insertar_finca()

    respuesta = client.get(f"/fincas/{finca_id}")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["id"] == finca_id
    assert datos["nombre"] == "Finca sintética de prueba"
    assert datos["superficie_ha"] == 1.0
    assert datos["parcelas"] == []
    assert datos["capas"] == [{"capa": "catastro", "estado": "ok", "motivo": None}]
    assert datos["estado_catastro"] == "ok"


def test_detalle_inexistente_devuelve_404_con_detail_de_texto(client) -> None:
    respuesta = client.get("/fincas/9999")

    assert respuesta.status_code == 404
    assert isinstance(respuesta.json()["detail"], str)
    assert respuesta.json()["detail"]
