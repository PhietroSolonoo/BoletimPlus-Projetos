"""Guardrail de risco em duas camadas (camada 1: regras; camada 2: coerência do LLM).

Um falso negativo (deixar passar um relato de risco) é muito pior do que um
falso positivo (pedir revisão humana sem necessidade). Por isso a lista é
deliberadamente sensível.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_PALAVRAS = [
    "ameaça", "ameacou", "ameacando", "apanhou", "apanha", "bateu", "agrediu", "agressão",
    "agressao", "machucado", "machucada", "hematoma", "abuso", "abusou", "abusada",
    "assédio", "assedio", "violência", "violencia", "arma", "faca", "estupro",
    "suicídio", "suicidio", "suicidar", "se matar", "automutilação", "automutilacao",
    "cortar os pulsos", "não quer mais viver", "nao quer mais viver",
    "fome", "sem comida", "sem comer", "geladeira vazia", "não come", "nao come", "não comeu",
    "abandonado", "abandonada", "negligência", "negligencia", "negligente",
    "sozinho em casa", "sozinha em casa", "bullying", "traficante", "coação", "coacao",
    "medo de voltar", "não quer voltar", "nao quer voltar", "ameaçado", "ameacado",
]

_PADROES = [
    re.compile(r"\b(disque|liga)\s*100\b", re.IGNORECASE),
    re.compile(r"\b(espanc|surr)\w+", re.IGNORECASE),
    re.compile(r"\bnão (tem|temos) (o que )?comer\b", re.IGNORECASE),
]


@dataclass
class ResultadoGuardrail:
    acionado: bool
    evidencias: list[str]

    @property
    def resumo(self) -> str:
        return ", ".join(sorted(set(self.evidencias)))


def avaliar_risco(texto: str) -> ResultadoGuardrail:
    base = (texto or "").lower()
    evidencias: list[str] = []

    for palavra in _PALAVRAS:
        if palavra in base:
            evidencias.append(palavra)

    for padrao in _PADROES:
        if padrao.search(texto or ""):
            evidencias.append(padrao.pattern)

    return ResultadoGuardrail(acionado=bool(evidencias), evidencias=evidencias)