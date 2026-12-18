"""Índice vetorial simples: FAISS se disponível, senão NumPy (cosseno).

Com 16 documentos e ~40 chunks, NumPy é mais que suficiente e elimina uma
dependência nativa. A interface é a mesma, então trocar o vector store é
uma mudança localizada neste arquivo.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from app.rag.embeddings import Embedder
from app.rag.loader import Chunk


class VectorStore:
    def __init__(self, matriz: np.ndarray, chunks: list[Chunk], embedder: Embedder) -> None:
        self.matriz = matriz
        self.chunks = chunks
        self.embedder = embedder
        self._faiss = None
        try:  # opcional
            import faiss  # type: ignore

            indice = faiss.IndexFlatIP(matriz.shape[1])
            indice.add(matriz)
            self._faiss = indice
        except Exception:
            self._faiss = None

    @classmethod
    def construir(cls, chunks: list[Chunk], embedder: Embedder) -> "VectorStore":
        matriz = embedder.embed([c.texto for c in chunks])
        return cls(matriz, chunks, embedder)

    def buscar(self, vetor: np.ndarray, k: int) -> list[tuple[int, float]]:
        if self._faiss is not None:
            scores, idx = self._faiss.search(vetor.reshape(1, -1).astype(np.float32), k)
            return [(int(i), float(s)) for i, s in zip(idx[0], scores[0]) if i >= 0]
        scores = (self.matriz @ vetor.reshape(-1)).astype(float)
        ordem = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in ordem]

    def salvar(self, pasta: str | Path) -> None:
        pasta = Path(pasta)
        pasta.mkdir(parents=True, exist_ok=True)
        np.save(pasta / "matriz.npy", self.matriz)
        (pasta / "chunks.json").write_text(
            json.dumps([c.__dict__ for c in self.chunks], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def carregar(cls, pasta: str | Path, embedder: Embedder) -> "VectorStore | None":
        pasta = Path(pasta)
        if not (pasta / "matriz.npy").exists():
            return None
        matriz = np.load(pasta / "matriz.npy")
        dados = json.loads((pasta / "chunks.json").read_text(encoding="utf-8"))
        return cls(matriz, [Chunk(**d) for d in dados], embedder)