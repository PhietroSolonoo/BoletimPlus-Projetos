"""Recuperação com limiar: se nada passar do score mínimo, devolvemos vazio.

Isso é deliberado: é melhor a IA dizer "sem apoio encontrado na base" do que
inventar um serviço que não existe.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from app.config import get_settings
from app.ia.schema import ContextoItem
from app.rag.embeddings import get_embedder
from app.rag.loader import Documento, carregar_documentos, dividir_em_chunks
from app.rag.vectorstore import VectorStore


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "").lower()).strip()


class RedeApoioIndex:
    def __init__(self, documentos: list[Documento]) -> None:
        self.documentos = {d.id: d for d in documentos}
        chunks = [c for d in documentos for c in dividir_em_chunks(d)]
        self._store = VectorStore.construir(chunks, get_embedder())

    @property
    def total_documentos(self) -> int:
        return len(self.documentos)

    @property
    def total_chunks(self) -> int:
        return len(self._store.chunks)

    def recuperar(self, consulta: str, k: int | None = None, min_score: float | None = None) -> list[ContextoItem]:
        cfg = get_settings()
        k = k or cfg.rag_top_k
        min_score = cfg.rag_min_score if min_score is None else min_score
        vetor = get_embedder().embed([consulta])[0]
        itens: list[ContextoItem] = []
        vistos: set[str] = set()
        for idx, score in self._store.buscar(vetor, k * 3):
            if score < min_score:
                continue
            chunk = self._store.chunks[idx]
            if chunk.doc_id in vistos:  
                continue
            vistos.add(chunk.doc_id)
            itens.append(ContextoItem(
                fonte_id=chunk.doc_id,
                titulo=chunk.titulo,
                categoria=chunk.categoria,
                trecho=chunk.texto,
                score=round(float(score), 4),
            ))
            if len(itens) >= k:
                break
        return itens

    def documento_existe(self, fonte_id: str) -> bool:
        return fonte_id in self.documentos

    def trecho_pertence(self, fonte_id: str, trecho: str) -> bool:
        doc = self.documentos.get(fonte_id)
        if not doc or not trecho:
            return False
        return _normalizar(trecho) in _normalizar(doc.conteudo)


@lru_cache
def get_index() -> RedeApoioIndex:
    return RedeApoioIndex(carregar_documentos())


def get_index_de(diretorio: Path | str) -> RedeApoioIndex:
    """Usado pelos testes para apontar para uma base temporária."""
    return RedeApoioIndex(carregar_documentos(diretorio))