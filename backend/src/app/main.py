from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import router
from app.config import settings
from app.db import init_db
from app.geo import ErrorGeoespacial

_MENSAJES_VALIDACION = {
    "missing": "Falta un dato obligatorio",
    "string_type": "Se esperaba un texto",
    "string_too_short": "El texto es demasiado corto",
    "string_too_long": "El texto es demasiado largo",
    "int_type": "Se esperaba un número entero",
    "int_parsing": "Se esperaba un número entero",
}


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="Forestal Manager",
    version="0.1.0",
    description="Demo de gestión forestal con datos del Catastro",
    lifespan=lifespan,
)
app.include_router(router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.lista_cors,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _mensaje_validacion(exc: RequestValidationError) -> str:
    """Convierte el primer error de Pydantic en una frase para el usuario."""
    errores = exc.errors()
    if not errores:
        return "La petición no es válida."

    primero = errores[0]
    tipo = str(primero.get("type", ""))

    if tipo == "value_error":
        detalle = primero.get("ctx", {}).get("error")
        if detalle:
            return str(detalle)

    if tipo == "json_invalid":
        return "El cuerpo de la petición no es un JSON válido."

    campo = ".".join(str(parte) for parte in primero.get("loc", ()) if parte != "body")
    mensaje = _MENSAJES_VALIDACION.get(tipo, "La petición no es válida")
    return f"{mensaje} (campo: {campo})." if campo else f"{mensaje}."


@app.exception_handler(ErrorGeoespacial)
async def _error_geoespacial(_request: Request, exc: ErrorGeoespacial) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(RequestValidationError)
async def _error_validacion(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": _mensaje_validacion(exc)})
