"""Configuración compartida de los tests de integración.

`tests/conftest.py` ya ha fijado `DATABASE_URL` a la base de pruebas
(`<nombre>_test`) antes de importar la aplicación. Aquí se crea si no existe, se
recrea el esquema y se vacía la tabla entre tests. Un guardián impide que los
fixtures borren datos si el engine no apunta exactamente a esa base.
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

_url_test = make_url(os.environ["DATABASE_URL"])


def _exigir_base_de_pruebas(destino: str | None) -> None:
    """Aborta antes de borrar nada si el destino no es la base de pruebas."""
    if destino != _url_test.database or not (destino or "").endswith("_test"):
        raise RuntimeError(
            "Los tests se niegan a borrar datos: el engine apunta a "
            f"«{destino}» y solo se permite la base de pruebas "
            f"«{_url_test.database}» (nombre terminado en _test)."
        )


@pytest.fixture(scope="session", autouse=True)
def _base_de_datos() -> None:
    admin = create_engine(_url_test.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conexion:
        existe = conexion.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :nombre"),
            {"nombre": _url_test.database},
        ).scalar()
        if not existe:
            conexion.execute(text(f'CREATE DATABASE "{_url_test.database}"'))
    admin.dispose()

    from app.db import engine, init_db
    from app.models import Base

    # La BD de test es desechable: se recrea el esquema en cada sesión para que
    # los cambios de columnas se apliquen sin Alembic.
    _exigir_base_de_pruebas(engine.url.database)
    Base.metadata.drop_all(bind=engine)
    init_db()
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def _tabla_limpia(_base_de_datos: None) -> None:
    from app.db import engine

    _exigir_base_de_pruebas(engine.url.database)
    with engine.begin() as conexion:
        conexion.execute(text("TRUNCATE TABLE fincas RESTART IDENTITY"))
    yield


@pytest.fixture()
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as cliente:
        yield cliente
