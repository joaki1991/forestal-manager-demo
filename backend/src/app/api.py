from collections.abc import Iterator
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import catastro, services
from app.db import get_db
from app.models import Finca
from app.schemas import FincaCreate, FincaOut, FincaResumen

router = APIRouter()

DbSession = Annotated[Session, Depends(get_db)]


def cliente_catastro() -> Iterator[httpx.Client]:
    """Cliente HTTP del Catastro. Los tests lo sustituyen por uno simulado."""
    with httpx.Client(timeout=catastro.TIMEOUT_S) as cliente:
        yield cliente


ClienteCatastro = Annotated[httpx.Client, Depends(cliente_catastro)]


@router.get("/fincas", response_model=list[FincaResumen], summary="Lista las fincas guardadas")
def listar_fincas(db: DbSession) -> list[Finca]:
    return list(db.scalars(select(Finca).order_by(Finca.id)))


@router.post(
    "/fincas",
    response_model=FincaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Da de alta una finca y calcula sus parcelas",
)
def crear_finca(datos: FincaCreate, db: DbSession, cliente: ClienteCatastro) -> Finca:
    """Valida, calcula y guarda la finca. Si el Catastro falla, se guarda igual."""
    return services.crear_finca(db, datos, cliente=cliente)


@router.get("/fincas/{finca_id}", response_model=FincaOut, summary="Detalle de una finca")
def obtener_finca(finca_id: int, db: DbSession) -> Finca:
    finca = db.get(Finca, finca_id)
    if finca is None:
        raise HTTPException(
            status_code=404,
            detail="No existe ninguna finca con ese identificador.",
        )
    return finca
