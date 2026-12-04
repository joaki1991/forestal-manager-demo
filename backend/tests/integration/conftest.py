# ruff: noqa: E402
"""Configuración compartida de los tests.

Los tests de integración usan un PostgreSQL real. Se deriva una base de datos
aparte (`<nombre>_test`) a partir de DATABASE_URL (o del `.env` del directorio de
trabajo) para no tocar la de desarrollo, y se crea si no existe. La variable se
fija antes de importar la app para que el engine apunte ahí.
"""

import os
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

_URL_POR_DEFECTO = "postgresql+psycopg://forestal:forestal@localhost:5439/forestal"


def _url_de_entorno() -> str:
    """DATABASE_URL del entorno o, si no está, del `.env` del directorio actual.

    La aplicación lee `.env` con pydantic-settings, pero este conftest se ejecuta
    antes de importarla. Sin Docker es habitual configurar solo `backend/.env`;
    así los tests usan la misma base que la aplicación. La variable de entorno
    sigue teniendo prioridad.
    """
    valor = os.getenv("DATABASE_URL")
    if valor:
        return valor

    archivo = Path(".env")
    if archivo.is_file():
        # utf-8-sig tolera el BOM que añaden algunos editores de Windows.
        for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
            clave, separador, resto = linea.strip().partition("=")
            if separador and clave == "DATABASE_URL":
                return resto.strip().strip('"').strip("'")

    return _URL_POR_DEFECTO


_url_base = make_url(_url_de_entorno())
_url_test = _url_base.set(database=f"{_url_base.database}_test")
os.environ["DATABASE_URL"] = _url_test.render_as_string(hide_password=False)

import pytest
from fastapi.testclient import TestClient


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
    Base.metadata.drop_all(bind=engine)
    init_db()
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def _tabla_limpia(_base_de_datos: None) -> None:
    from app.db import engine

    with engine.begin() as conexion:
        conexion.execute(text("TRUNCATE TABLE fincas RESTART IDENTITY"))
    yield


@pytest.fixture()
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as cliente:
        yield cliente
