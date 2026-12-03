from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import router
from app.db import init_db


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
