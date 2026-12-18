from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    routes_alertas,
    routes_alunos,
    routes_chamadas,
    routes_health,
    routes_justificativas,
)
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # SQLite de demonstração
    yield


app = FastAPI(
    title="EscolaPlus — Acolhimento Escolar",
    description=(
        "Detecção precoce de faltas com acolhimento. A IA apenas apoia a triagem; "
        "nenhuma decisão é automática contra aluno ou família."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo; em produção restringir ao domínio do app Mobile
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_chamadas.router)
app.include_router(routes_alertas.router)
app.include_router(routes_alunos.router)
app.include_router(routes_justificativas.router)
app.include_router(routes_health.router)