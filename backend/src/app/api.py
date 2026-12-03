from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Finca
from app.schemas import FincaOut, FincaResumen

router = APIRouter()

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/fincas", response_model=list[FincaResumen], summary="Lista las fincas guardadas")
def listar_fincas(db: DbSession) -> list[Finca]:
    return list(db.scalars(select(Finca).order_by(Finca.id)))


@router.get("/fincas/{finca_id}", response_model=FincaOut, summary="Detalle de una finca")
def obtener_finca(finca_id: int, db: DbSession) -> Finca:
    finca = db.get(Finca, finca_id)
    if finca is None:
        raise HTTPException(
            status_code=404,
            detail="No existe ninguna finca con ese identificador.",
        )
    return finca
