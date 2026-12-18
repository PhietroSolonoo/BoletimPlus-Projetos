"""Modelo relacional mínimo da demonstração (SQLite).

Em produção, estas tabelas mapeiam para o banco Oracle do grupo e são
expostas pela API Java/.NET. Aqui usamos SQLite para rodar do zero.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _uuid() -> str:
    return uuid.uuid4().hex


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class Aluno(Base):
    __tablename__ = "alunos"

    # Id pseudonimizado: nunca guardamos nome real, CPF ou endereço.
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    codigo_pseudonimo: Mapped[str] = mapped_column(String(32), unique=True)
    turma: Mapped[str] = mapped_column(String(32))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)

    presencas: Mapped[list["Presenca"]] = relationship(back_populates="aluno")
    observacoes: Mapped[list["ObservacaoProfessor"]] = relationship(back_populates="aluno")
    alertas: Mapped[list["Alerta"]] = relationship(back_populates="aluno")
    justificativas: Mapped[list["Justificativa"]] = relationship(back_populates="aluno")


class Presenca(Base):
    __tablename__ = "presencas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aluno_id: Mapped[str] = mapped_column(ForeignKey("alunos.id"), index=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    presente: Mapped[bool] = mapped_column(Boolean)
    justificada: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)

    aluno: Mapped[Aluno] = relationship(back_populates="presencas")


class ObservacaoProfessor(Base):
    __tablename__ = "observacoes_professor"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aluno_id: Mapped[str] = mapped_column(ForeignKey("alunos.id"), index=True)
    autor: Mapped[str] = mapped_column(String(64))  # matrícula funcional, não nome
    texto: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)

    aluno: Mapped[Aluno] = relationship(back_populates="observacoes")


class Alerta(Base):
    __tablename__ = "alertas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aluno_id: Mapped[str] = mapped_column(ForeignKey("alunos.id"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="aberto")  # aberto | encerrado
    motivo: Mapped[str] = mapped_column(Text)
    faltas_consecutivas: Mapped[int] = mapped_column(Integer, default=0)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)
    encerrado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    aluno: Mapped[Aluno] = relationship(back_populates="alertas")
    acoes: Mapped[list["AcaoCoordenacao"]] = relationship(back_populates="alerta")


class Justificativa(Base):
    __tablename__ = "justificativas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aluno_id: Mapped[str] = mapped_column(ForeignKey("alunos.id"), index=True)
    alerta_id: Mapped[int | None] = mapped_column(ForeignKey("alertas.id"), nullable=True)
    # Guardamos SOMENTE o texto já anonimizado (PII removida na entrada).
    texto_anonimizado: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)

    aluno: Mapped[Aluno] = relationship(back_populates="justificativas")
    analise: Mapped["AnaliseIA | None"] = relationship(back_populates="justificativa", uselist=False)


class AnaliseIA(Base):
    __tablename__ = "analises_ia"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    justificativa_id: Mapped[int] = mapped_column(ForeignKey("justificativas.id"), unique=True)
    categoria: Mapped[str] = mapped_column(String(32))
    resumo: Mapped[str] = mapped_column(Text)
    urgencia: Mapped[str] = mapped_column(String(16))
    requer_atencao_humana: Mapped[bool] = mapped_column(Boolean)
    justificativa_da_urgencia: Mapped[str] = mapped_column(Text)
    apoios_json: Mapped[str] = mapped_column(Text, default="[]")
    guardrail_acionado: Mapped[bool] = mapped_column(Boolean, default=False)
    fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    citacoes_descartadas: Mapped[int] = mapped_column(Integer, default=0)
    erro: Mapped[str | None] = mapped_column(Text, nullable=True)
    latencia_ms: Mapped[float] = mapped_column(Float, default=0.0)
    provedor: Mapped[str] = mapped_column(String(32), default="mock")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)

    justificativa: Mapped[Justificativa] = relationship(back_populates="analise")


class AcaoCoordenacao(Base):
    __tablename__ = "acoes_coordenacao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alerta_id: Mapped[int] = mapped_column(ForeignKey("alertas.id"), index=True)
    coordenador: Mapped[str] = mapped_column(String(64))
    acao: Mapped[str] = mapped_column(String(120))
    observacao: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)

    alerta: Mapped[Alerta] = relationship(back_populates="acoes")