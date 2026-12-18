from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AcaoCoordenacao, Alerta
from app.db.session import get_db
from app.schemas import AlertaOut, EncerrarAlertaIn

router = APIRouter(prefix="/alertas", tags=["Coordenação"])


@router.get("", response_model=list[AlertaOut], summary="Lista alertas (padrão: abertos)")
def listar_alertas(status: str | None = "aberto", db: Session = Depends(get_db)) -> list[AlertaOut]:
    stmt = select(Alerta).order_by(Alerta.criado_em.desc())
    if status:
        stmt = stmt.where(Alerta.status == status)
    return [AlertaOut.model_validate(a) for a in db.scalars(stmt).all()]


@router.get("/{alerta_id}", response_model=AlertaOut, summary="Detalha um alerta")
def obter_alerta(alerta_id: int, db: Session = Depends(get_db)) -> AlertaOut:
    alerta = db.get(Alerta, alerta_id)
    if not alerta:
        raise HTTPException(status_code=404, detail="alerta não encontrado")
    return AlertaOut.model_validate(alerta)


@router.patch("/{alerta_id}/encerrar", response_model=AlertaOut, summary="Encerra o alerta com ação registrada")
def encerrar_alerta(alerta_id: int, payload: EncerrarAlertaIn, db: Session = Depends(get_db)) -> AlertaOut:
    alerta = db.get(Alerta, alerta_id)
    if not alerta:
        raise HTTPException(status_code=404, detail="alerta não encontrado")
    if alerta.status == "encerrado":
        raise HTTPException(status_code=409, detail="alerta já encerrado")

    alerta.status = "encerrado"
    alerta.encerrado_em = datetime.now(timezone.utc)
    db.add(AcaoCoordenacao(
        alerta_id=alerta.id,
        coordenador=payload.coordenador,
        acao=payload.acao,
        observacao=payload.observacao,
    ))
    db.commit()
    db.refresh(alerta)
    return AlertaOut.model_validate(alerta)