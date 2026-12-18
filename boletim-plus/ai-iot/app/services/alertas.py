from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Alerta, Presenca
from app.services.faltas import RegistroPresenca, datas_da_sequencia, faltas_consecutivas


def _registros_do_aluno(db: Session, aluno_id: str) -> list[RegistroPresenca]:
    presencas = db.scalars(select(Presenca).where(Presenca.aluno_id == aluno_id)).all()
    return [RegistroPresenca(p.data, p.presente, p.justificada) for p in presencas]


def reavaliar_alerta(db: Session, aluno_id: str) -> tuple[bool, Alerta | None]:
    """Aplica a regra após uma nova chamada. Nunca pune: apenas informa a coordenação."""
    limite = get_settings().faltas_limite
    registros = _registros_do_aluno(db, aluno_id)
    sequencia = faltas_consecutivas(registros)

    if sequencia < limite:
        return False, None

    # Não duplicar alerta: se já existe um aberto, não cria outro.
    existente = db.scalars(
        select(Alerta).where(Alerta.aluno_id == aluno_id, Alerta.status == "aberto")
    ).first()
    if existente:
        existente.faltas_consecutivas = sequencia
        db.commit()
        return False, existente

    datas = datas_da_sequencia(registros)
    motivo = (
        f"{sequencia} faltas consecutivas não justificadas "
        f"entre {datas[0].isoformat()} e {datas[-1].isoformat()}. "
        "Alerta informativo para acolhimento — nenhuma ação automática foi tomada."
    )
    alerta = Alerta(aluno_id=aluno_id, status="aberto", motivo=motivo, faltas_consecutivas=sequencia)
    db.add(alerta)
    db.commit()
    db.refresh(alerta)
    return True, alerta