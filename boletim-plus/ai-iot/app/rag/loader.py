"""Leitura dos documentos Markdown da rede de apoio """
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DIR_PADRAO = Path(__file__).resolve().parents[2] / "data" / "rede_apoio"


@dataclass(frozen=True)
class Documento:
    id: str
    titulo: str
    categoria: str
    conteudo: str
    caminho: str


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    titulo: str
    categoria: str
    texto: str


def _parse_frontmatter(bruto: str) -> tuple[dict[str, str], str]:
    if not bruto.startswith("---"):
        return {}, bruto
    _, resto = bruto.split("---", 1)
    meta_txt, corpo = resto.split("---", 1)
    meta: dict[str, str] = {}
    for linha in meta_txt.strip().splitlines():
        if ":" in linha:
            chave, valor = linha.split(":", 1)
            meta[chave.strip()] = valor.strip()
    return meta, corpo.strip()


def carregar_documentos(diretorio: Path | str | None = None) -> list[Documento]:
    pasta = Path(diretorio) if diretorio else DIR_PADRAO
    docs: list[Documento] = []
    for caminho in sorted(pasta.glob("*.md")):
        meta, corpo = _parse_frontmatter(caminho.read_text(encoding="utf-8"))
        if "id" not in meta:
            raise ValueError(f"documento sem id no frontmatter: {caminho}")
        docs.append(
            Documento(
                id=meta["id"],
                titulo=meta.get("titulo", meta["id"]),
                categoria=meta.get("categoria", "outro"),
                conteudo=corpo,
                caminho=str(caminho),
            )
        )
    if not docs:
        raise FileNotFoundError(f"nenhum documento .md encontrado em {pasta}")
    return docs


def dividir_em_chunks(doc: Documento, max_chars: int = 700, overlap: int = 120) -> list[Chunk]:
    """Chunking por parágrafos, com overlap para não cortar orientações no meio."""
    paragrafos = [p.strip() for p in doc.conteudo.split("\n\n") if p.strip()]
    chunks: list[Chunk] = []
    buffer = ""
    for p in paragrafos:
        if len(buffer) + len(p) + 2 <= max_chars:
            buffer = f"{buffer}\n\n{p}".strip()
        else:
            if buffer:
                chunks.append(Chunk(doc.id, doc.titulo, doc.categoria, buffer))
            cauda = buffer[-overlap:] if buffer else ""
            buffer = f"{cauda}\n\n{p}".strip() if cauda else p
    if buffer:
        chunks.append(Chunk(doc.id, doc.titulo, doc.categoria, buffer))
    return chunks