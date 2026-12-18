
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class ChamadaIn(BaseModel):
    aluno_id: str
    data: date
    presente: bool
    justificada: bool = False


class ChamadaOut(BaseModel):
    presenca_id: int
    alerta_criado: bool
    alerta_id: int | None = None


class ObservacaoIn(BaseModel):
    aluno_id: str
    autor: str = Field(
        description="Matrícula funcional do professor (não usar nome)"
    )
    texto: str


class ObservacaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    aluno_id: str
    autor: str
    texto: str
    criado_em: datetime


class AlertaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    aluno_id: str
    status: str
    motivo: str
    faltas_consecutivas: int
    criado_em: datetime
    encerrado_em: datetime | None = None


class EncerrarAlertaIn(BaseModel):
    coordenador: str = Field(description="Matrícula funcional")
    acao: str
    observacao: str


class JustificativaIn(BaseModel):
    aluno_id: str
    texto: str
    alerta_id: int | None = None
    nomes_a_anonimizar: list[str] = Field(
        default_factory=list,
        description="Nomes citados no texto; usados só para anonimizar e NÃO armazenados.",
    )


class JustificativaOut(BaseModel):
    id: int
    aluno_id: str
    alerta_id: int | None
    texto_anonimizado: str
    criado_em: datetime
    analise: dict | None = None


class HealthOut(BaseModel):
    status: str
    database: str
    provedor_llm: str
    documentos_rede_apoio: int
    chunks_indexados: int
