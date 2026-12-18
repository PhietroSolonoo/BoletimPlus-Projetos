from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Banco em arquivo temporário (SQLite em memória não compartilha conexões com TestClient)
_TMP = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["FALTAS_LIMITE"] = "3"

from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402

_engine = create_engine(f"sqlite:///{_TMP}/test.db", connect_args={"check_same_thread": False})
_TestingSession = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.drop_all(bind=_engine)
    Base.metadata.create_all(bind=_engine)
    db = _TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def client(db_session):
    def _get_db_override():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _get_db_override
    Base.metadata.create_all(bind=_engine)
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def aluno(client):
    r = client.post("/chamadas", json={
        "aluno_id": "__placeholder__",
        "data": "2026-10-05",
        "presente": True,
    })
    # Como o endpoint exige aluno existente, criamos direto no DB via seed-like
    # (o teste de criação de aluno é coberto pelo seed; aqui usamos um helper).
    from app.db.models import Aluno
    from app.db.session import SessionLocal
    db = SessionLocal()
    try:
        a = Aluno(codigo_pseudonimo="AL-TEST", turma="9A")
        db.add(a)
        db.commit()
        db.refresh(a)
        return {"id": a.id, "codigo": a.codigo_pseudonimo}
    finally:
        db.close()