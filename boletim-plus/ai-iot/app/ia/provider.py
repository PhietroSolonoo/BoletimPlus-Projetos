"""Interface única de LLM + fábrica por variável de ambiente.

Por que uma interface? Para trocar o Ollama pelo mock offline (ou por outro
provedor) sem tocar no serviço de análise. Isso é o que permite rodar a demonstração
sem internet e sem chave de API.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.config import get_settings
from app.ia.schema import ContextoItem


class LLMProvider(ABC):
    nome: str = "base"

    @abstractmethod
    def gerar_json(
        self,
        *,
        system: str,
        user: str,
        justificativa: str,
        contexto: list[ContextoItem],
    ) -> str:
        """Devolve uma string JSON. Erros devem ser levantados como exceção."""
        raise NotImplementedError


def get_provider(nome: str | None = None) -> LLMProvider:
    escolhido = (nome or get_settings().llm_provider or "mock").strip().lower()
    if escolhido == "ollama":
        from app.ia.ollama_provider import OllamaProvider

        return OllamaProvider()
    from app.ia.mock_provider import MockProvider

    return MockProvider()