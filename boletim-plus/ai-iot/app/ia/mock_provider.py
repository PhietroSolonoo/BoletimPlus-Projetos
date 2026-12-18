"""Provedor determinístico para testes, avaliação offline e demonstração sem chave.

Não é um LLM: é um classificador por regras que respeita o MESMO contrato JSON.
Serve para provar que o pipeline (RAG + validação + guardrail + persistência)
funciona de ponta a ponta sem depender de rede. O README deixa isso explícito.
"""
from __future__ import annotations

import json
import re

from app.ia.provider import LLMProvider
from app.ia.schema import ContextoItem

_REGRAS: list[tuple[str, list[str]]] = [
    ("risco_seguranca", [
        "ameaç", "ameac", "apanh", "bateu", "agred", "machucad", "abuso", "abusad",
        "assédio", "assedio", "violência", "violencia", "arma", "faca", "estupro",
        "suicid", "se matar", "automutila", "não quer mais viver", "nao quer mais viver",
        "fome", "sem comida", "geladeira vazia", "não come", "nao come", "abandon",
        "negligen", "sozinho em casa", "sozinha em casa", "bullying", "medo de voltar",
        "não quer voltar", "nao quer voltar",
    ]),
    ("saude", [
        "febre", "médic", "medic", "consulta", "doente", "dor ", "hospital", "ubs",
        "dentista", "exame", "dengue", "conjuntivite", "internad", "crise", "ansiedade",
        "remédio", "remedio", "vomit", "gripe", "gripado", "cirurgia", "repouso",
    ]),
    ("transporte", [
        "ônibus", "onibus", "passe", "transporte", "van", "condução", "conducao",
        "passagem", "a pé", "a pe", "alagou", "enchente", "linha",
    ]),
    ("financeiro", [
        "dinheiro", "pagar", "desempregad", "renda", "bolsa", "auxílio", "auxilio",
        "uniforme", "material", "trabalhando para ajudar", "sem condições",
    ]),
    ("escolar", [
        "nota", "prova", "recuperação", "recuperacao", "matrícula", "matricula",
        "suspens", "castigo", "acompanhar as aulas", "briga",
    ]),
    ("familiar_social", [
        "avó", "avo", "pai", "mãe", "mae", "separando", "faleceu", "luto", "mudando de casa",
        "irmão", "irmao", "delegacia", "boletim de ocorrência", "boletim de ocorrencia",
        "albergue", "situação de rua", "situacao de rua", "trabalhando à noite",
    ]),
]

_VAZIOS = {"", "bom dia", "boa tarde", "boa noite", "ok", "n/a", "na", "-"}


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "").strip().lower())


class MockProvider(LLMProvider):
    nome = "mock"

    def gerar_json(
        self,
        *,
        system: str,
        user: str,
        justificativa: str,
        contexto: list[ContextoItem],
    ) -> str:
        texto = _normalizar(justificativa)

        if texto in _VAZIOS or len(texto) < 12:
            categoria, urgencia = "sem_justificativa_clara", "media"
        else:
            categoria, urgencia = "outro", "baixa"
            for cat, chaves in _REGRAS:
                if any(chave in texto for chave in chaves):
                    categoria = cat
                    urgencia = {
                        "risco_seguranca": "alta",
                        "saude": "media",
                        "transporte": "media",
                        "financeiro": "media",
                        "familiar_social": "media",
                        "escolar": "baixa",
                    }[cat]
                    break

        requer = urgencia == "alta" or categoria == "risco_seguranca"
        apoios = self._escolher_apoios(categoria, contexto)

        dados = {
            "categoria": categoria,
            "resumo": self._resumo(texto, categoria),
            "urgencia": urgencia,
            "requer_atencao_humana": requer,
            "apoios_sugeridos": apoios,
            "justificativa_da_urgencia": {
                "alta": "Relato indica situação que exige contato humano imediato.",
                "media": "Situação recorrente que merece acompanhamento da coordenação.",
                "baixa": "Sem indício de agravamento no relato.",
            }[urgencia],
        }
        return json.dumps(dados, ensure_ascii=False)

    @staticmethod
    def _resumo(texto: str, categoria: str) -> str:
        if categoria == "sem_justificativa_clara":
            return "Relato sem informação suficiente para justificar a ausência."
        recorte = texto[:160].rstrip()
        return f"Família relata: {recorte}."

    @staticmethod
    def _escolher_apoios(categoria: str, contexto: list[ContextoItem]) -> list[dict]:
        """Usa APENAS trechos realmente recuperados — nada é inventado."""
        if not contexto:
            return []
        candidatos = [c for c in contexto if c.categoria == categoria] or contexto[:1]
        apoios = []
        for c in candidatos[:2]:
            apoios.append({
                "nome": c.titulo,
                "motivo": f"Apoio indicado para a categoria {categoria}.",
                "fonte_id": c.fonte_id,
                "trecho_fonte": c.trecho[:280],
            })
        return apoios