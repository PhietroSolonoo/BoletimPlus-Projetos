"""Regra de faltas: função PURA, determinística e testável.

Decisão de projeto: NÃO usamos IA aqui. A regra que dispara um alerta sobre
uma criança precisa ser auditável e explicável ("por que este alerta existe?").
A IA entra depois, apenas na triagem da justificativa da família.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Sequence


@dataclass(frozen=True)
class RegistroPresenca:
    data: date
    presente: bool
    justificada: bool = False


def _eh_dia_letivo(d: date) -> bool:
    """Sábado/domingo não entram na contagem (a escola não faz chamada nesses dias)."""
    return d.weekday() < 5


def faltas_consecutivas(registros: Iterable[RegistroPresenca]) -> int:
    """Quantidade de faltas NÃO justificadas no fim da série (streak atual).

    Regras:
    - presença quebra a sequência;
    - falta justificada também quebra a sequência (é uma ausência explicada);
    - fim de semana é ignorado;
    - registros são ordenados por data antes do cálculo.
    """
    ordenados: Sequence[RegistroPresenca] = sorted(
        (r for r in registros if _eh_dia_letivo(r.data)), key=lambda r: r.data
    )
    sequencia = 0
    for r in ordenados:
        if r.presente or r.justificada:
            sequencia = 0
        else:
            sequencia += 1
    return sequencia


def datas_da_sequencia(registros: Iterable[RegistroPresenca]) -> list[date]:
    """Datas que compõem a sequência atual de faltas (para o texto do alerta)."""
    ordenados = sorted((r for r in registros if _eh_dia_letivo(r.data)), key=lambda r: r.data)
    seq: list[date] = []
    for r in ordenados:
        if r.presente or r.justificada:
            seq = []
        else:
            seq.append(r.data)
    return seq


def deve_gerar_alerta(registros: Iterable[RegistroPresenca], limite: int) -> bool:
    if limite < 1:
        raise ValueError("limite de faltas deve ser >= 1")
    return faltas_consecutivas(registros) >= limite