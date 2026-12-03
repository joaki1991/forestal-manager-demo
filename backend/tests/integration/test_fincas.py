"""Contrato de los endpoints de lectura contra PostgreSQL real.

La geometría y la superficie son datos sintéticos de test, no del Catastro.
"""

from app.db import SessionLocal
from app.models import Finca

WKT_SINTETICO = (
    "POLYGON ((578000 4456000, 578100 4456000, 578100 4456100, " "578000 4456100, 578000 4456000))"
)


def _insertar_finca(nombre: str = "Finca sintética de prueba") -> int:
    with SessionLocal() as db:
        finca = Finca(
            nombre=nombre,
            geometria_wkt=WKT_SINTETICO,
            crs="EPSG:23030",
            superficie_ha=1.0,
            parcelas=[],
            capas=[],
        )
        db.add(finca)
        db.commit()
        return finca.id


def test_listado_vacio(client) -> None:
    respuesta = client.get("/fincas")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listado_devuelve_solo_los_campos_del_contrato(client) -> None:
    _insertar_finca()

    respuesta = client.get("/fincas")

    assert respuesta.status_code == 200
    [finca] = respuesta.json()
    assert set(finca) == {"id", "nombre", "superficie_ha"}


def test_detalle_de_finca_existente(client) -> None:
    finca_id = _insertar_finca()

    respuesta = client.get(f"/fincas/{finca_id}")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["id"] == finca_id
    assert datos["nombre"] == "Finca sintética de prueba"
    assert datos["superficie_ha"] == 1.0
    assert datos["parcelas"] == []
    assert datos["capas"] == []


def test_detalle_inexistente_devuelve_404_con_detail_de_texto(client) -> None:
    respuesta = client.get("/fincas/9999")

    assert respuesta.status_code == 404
    assert isinstance(respuesta.json()["detail"], str)
    assert respuesta.json()["detail"]
