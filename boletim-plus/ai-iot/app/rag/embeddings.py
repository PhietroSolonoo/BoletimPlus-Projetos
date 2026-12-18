"""Embeddings com dois backends.

1) sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2): melhor qualidade
   semântica em português, porém exige download (~470 MB).
2) HashingEmbedder: determinístico, offline, zero dependências pesadas. É o padrão
   da demonstração para garantir "clone limpo -> roda em 2 minutos".

Justificativa no README: embeddings locais evitam mandar texto de família para
APIs de terceiros e não têm custo por consulta.
"""
from __future__ import annotations

import zlib
from abc import ABC, abstractmethod
from functools import lru_cache

import numpy as np

from app.config import get_settings


class Embedder(ABC):
    nome: str
    dim: int

    @abstractmethod
    def embed(self, textos: list[str]) -> np.ndarray:
        """Retorna matriz (n, dim) com vetores L2-normalizados."""


class HashingEmbedder(Embedder):
    nome = "hashing-char3"
    dim = 512

    @staticmethod
    def _normalizar(texto: str) -> str:
        return " ".join((texto or "").lower().split())

    def _vetor(self, texto: str) -> np.ndarray:
        vetor = np.zeros(self.dim, dtype=np.float32)
        base = f" {self._normalizar(texto)} "
        for i in range(len(base) - 2):
            gram = base[i : i + 3]
            vetor[zlib.crc32(gram.encode("utf-8")) % self.dim] += 1.0
        return vetor

    def embed(self, textos: list[str]) -> np.ndarray:
        matriz = np.vstack([self._vetor(t) for t in textos]) if textos else np.zeros((0, self.dim))
        normas = np.linalg.norm(matriz, axis=1, keepdims=True)
        normas[normas == 0] = 1.0
        return matriz / normas


class SentenceTransformerEmbedder(Embedder):
    nome = "paraphrase-multilingual-MiniLM-L12-v2"

    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer  # import tardio

        self._modelo = SentenceTransformer(self.nome)
        self.dim = int(self._modelo.get_sentence_embedding_dimension())

    def embed(self, textos: list[str]) -> np.ndarray:
        return np.asarray(
            self._modelo.encode(textos, normalize_embeddings=True, show_progress_bar=False),
            dtype=np.float32,
        )


@lru_cache
def get_embedder() -> Embedder:
    cfg = get_settings()
    if cfg.rag_use_sentence_transformers:
        try:
            return SentenceTransformerEmbedder()
        except Exception:  # pacote ausente ou sem internet -> degrada com segurança
            pass
    return HashingEmbedder()