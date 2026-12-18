from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

Categoria = Literal[
    "saude", "transporte", "familiar_social", "financeiro",
    "escolar", "risco_seguranca", "outro", "sem_justificativa_clara",
]
Urgencia = Literal["baixa", "media", "alta"]


class ContextoItem(BaseModel):
    """Trecho recuperado da base de rede de apoio."""
    fonte_id: str
    titulo: str
    categoria: str
    trecho: str
    score: float


class ApoioSugerido(BaseModel):
    nome: str
    motivo: str
    fonte_id: str
    trecho_fonte: str


class AnaliseIAOut(BaseModel):
    categoria: Categoria
    resumo: str = Field(max_length=600)
    urgencia: Urgencia
    requer_atencao_humana: bool
    apoios_sugeridos: list[ApoioSugerido] = Field(default_factory=list)
    justificativa_da_urgencia: str = Field(default="", max_length=400)

    @model_validator(mode="after")
    def _coerencia(self) -> "AnaliseIAOut":
        # Coerência mínima exigida pelo contrato: risco/urgência alta => atenção humana.
        if self.urgencia == "alta" or self.categoria == "risco_seguranca":
            self.requer_atencao_humana = True
        return self


class AnaliseIAResposta(AnaliseIAOut):
    """Saída da API: inclui metadados de execução."""
    id: int
    justificativa_id: int
    provedor: str
    fallback: bool
    guardrail_acionado: bool
    citacoes_descartadas: int
    latencia_ms: float
    criado_em: str