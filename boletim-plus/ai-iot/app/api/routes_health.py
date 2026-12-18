
import logging

from fastapi import APIRouter
from sqlalchemy import text

from app.config import get_settings
from app.db.session import engine
from app.rag.retriever import get_index

router = APIRouter(tags=["Infra"])

logger = logging.getLogger(__name__)


@router.get("/health", summary="Verificação de saúde")
def health() -> dict:
    componentes = {
        "database": "ok",
        "rag": "ok",
    }

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Falha na verificação de saúde do banco de dados")
        componentes["database"] = "indisponivel"

    documentos = 0
    chunks = 0

    try:
        index = get_index()
        documentos = index.total_documentos
        chunks = index.total_chunks
    except Exception:
        logger.exception("Falha na verificação de saúde do índice RAG")
        componentes["rag"] = "indisponivel"

    degradado = any(
        status != "ok" for status in componentes.values()
    )

    return {
        "status": "degradado" if degradado else "ok",
        **componentes,
        "provedor_llm": get_settings().llm_provider,
        "documentos_rede_apoio": documentos,
        "chunks_indexados": chunks,
    }
