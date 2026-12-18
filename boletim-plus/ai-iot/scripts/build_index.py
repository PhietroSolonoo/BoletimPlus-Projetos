"""Opcional: pré-computa o índice vetorial em ./.index para acelerar startup."""
from pathlib import Path

from app.config import get_settings
from app.rag.embeddings import get_embedder
from app.rag.loader import carregar_documentos, dividir_em_chunks
from app.rag.vectorstore import VectorStore


def main() -> None:
    cfg = get_settings()
    docs = carregar_documentos()
    chunks = [c for d in docs for c in dividir_em_chunks(d)]
    store = VectorStore.construir(chunks, get_embedder())
    store.salvar(cfg.rag_index_dir)
    print(f"Índice salvo em {cfg.rag_index_dir}: {len(docs)} docs, {len(chunks)} chunks.")


if __name__ == "__main__":
    main()