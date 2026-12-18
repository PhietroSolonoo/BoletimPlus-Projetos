"""Popula o SQLite com os 6 casos reais de uso exigidos pelo PAPEL.txt.

Executar: python -m scripts.seed
Idempotente: apaga o banco e recria.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from sqlalchemy import select

from app.db.base import Base
from app.db.models import Aluno, Justificativa, ObservacaoProfessor, Presenca
from app.db.session import SessionLocal, engine
from app.security.scrubber import anonimizar
from app.services.alertas import reavaliar_alerta

SEED = Path(__file__).resolve().parents[1] / "data" / "seed"


def _carregar(nome: str):
    return json.loads((SEED / nome).read_text(encoding="utf-8"))


def seed() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 1) Alunos
        mapa: dict[str, Aluno] = {}
        for item in _carregar("alunos.json"):
            a = Aluno(codigo_pseudonimo=item["codigo_pseudonimo"], turma=item["turma"])
            db.add(a)
            mapa[item["codigo_pseudonimo"]] = a
        db.commit()
        for a in mapa.values():
            db.refresh(a)

        # 2) Presenças
        for item in _carregar("presencas.json"):
            aluno = mapa[item["codigo"]]
            db.add(Presenca(
                aluno_id=aluno.id,
                data=date.fromisoformat(item["data"]),
                presente=item["presente"],
                justificada=item["justificada"],
            ))
        db.commit()

        # 3) Reavalia alertas para cada aluno com falta
        for codigo, aluno in mapa.items():
            reavaliar_alerta(db, aluno.id)

        # 4) Observações
        for item in _carregar("observacoes.json"):
            aluno = mapa[item["codigo"]]
            texto = anonimizar(item["texto"]).texto
            db.add(ObservacaoProfessor(
                aluno_id=aluno.id, autor=item["autor"], texto=texto,
            ))
        db.commit()

        # 5) Justificativas (texto já anonimizado)
        for item in _carregar("justificativas.json"):
            aluno = mapa[item["codigo"]]
            limpo = anonimizar(
                item["texto"], nomes_aluno=item.get("nomes_a_anonimizar", [])
            ).texto
            db.add(Justificativa(
                aluno_id=aluno.id, texto_anonimizado=limpo,
            ))
        db.commit()

        # 6) Relatório
        print(f"Alunos:          {db.query(Aluno).count()}")
        print(f"Presenças:       {db.query(Presenca).count()}")
        print(f"Observações:     {db.query(ObservacaoProfessor).count()}")
        print(f"Justificativas:  {db.query(Justificativa).count()}")
        print(f"Alertas:         {db.query(__import__('app.db.models', fromlist=['Alerta']).Alerta).count()}")
        print("Seed OK.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()