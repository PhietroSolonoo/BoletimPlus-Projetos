"""Anonimização de PII ANTES de qualquer chamada ao LLM.

Filosofia: o provedor de IA nunca precisa saber quem é o aluno. Removemos
CPF, e-mail, telefone, CEP, endereço e nomes conhecidos.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Ordem importa: CPF antes de telefone para não haver casamento parcial.
_PADROES: list[tuple[str, re.Pattern[str]]] = [
    ("CPF", re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("CEP", re.compile(r"\b\d{5}-\d{3}\b")),
    (
        "TELEFONE",
        re.compile(r"(?:\+?55[\s-]*)?(?:\(?\d{2}\)?[\s-]*)?9?\d{4}[\s-]?\d{4}\b"),
    ),
    (
        "ENDERECO",
        re.compile(
            r"\b(?:rua|r\.|avenida|av\.|travessa|alameda|estrada|rodovia|viela)\s+"
            r"[^\n,.;]{3,60}",
            re.IGNORECASE,
        ),
    ),
]


@dataclass
class ResultadoScrub:
    texto: str
    achados: dict[str, int] = field(default_factory=dict)

    @property
    def houve_remocao(self) -> bool:
        return bool(self.achados)


def _substituir_nomes(texto: str, nomes: list[str] | None, marcador: str) -> tuple[str, int]:
    total = 0
    for nome in nomes or []:
        nome = (nome or "").strip()
        if len(nome) < 3:
            continue
        padrao = re.compile(rf"\b{re.escape(nome)}\b", re.IGNORECASE)
        texto, n = padrao.subn(marcador, texto)
        total += n
    return texto, total


def anonimizar(
    texto: str,
    *,
    nomes_aluno: list[str] | None = None,
    nomes_responsavel: list[str] | None = None,
) -> ResultadoScrub:
    achados: dict[str, int] = {}
    resultado = texto or ""

    for rotulo, padrao in _PADROES:
        resultado, n = padrao.subn(f"[{rotulo}]", resultado)
        if n:
            achados[rotulo] = achados.get(rotulo, 0) + n

    resultado, n_aluno = _substituir_nomes(resultado, nomes_aluno, "[ALUNO]")
    resultado, n_resp = _substituir_nomes(resultado, nomes_responsavel, "[RESPONSAVEL]")
    if n_aluno:
        achados["NOME_ALUNO"] = n_aluno
    if n_resp:
        achados["NOME_RESPONSAVEL"] = n_resp

    return ResultadoScrub(texto=resultado, achados=achados)