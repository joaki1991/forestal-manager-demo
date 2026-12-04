"""Configuración global de los tests.

Fija ``DATABASE_URL`` a una base de datos de pruebas **antes** de que ningún test
importe la aplicación. Así el engine de la app nunca puede quedar apuntando a la
base de desarrollo, aunque pytest recolecte primero los tests unitarios.

La base de pruebas se deriva de la configurada para la aplicación añadiendo
``_test`` al nombre. La variable de entorno sigue teniendo prioridad sobre
``.env``; si no hay ninguna, se usa el valor por defecto de desarrollo.
"""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy.engine import make_url

_URL_POR_DEFECTO = "postgresql+psycopg://forestal:forestal@localhost:5439/forestal"


def _url_de_entorno() -> str:
    """DATABASE_URL del entorno o, si no está, del `.env` del directorio actual."""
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


_url_desarrollo = make_url(_url_de_entorno())
_url_pruebas = _url_desarrollo.set(database=f"{_url_desarrollo.database}_test")

# Se fija antes de importar app.config/app.db en cualquier test.
os.environ["DATABASE_URL"] = _url_pruebas.render_as_string(hide_password=False)
