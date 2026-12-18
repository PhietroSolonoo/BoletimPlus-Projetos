from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import Aluno, ObservacaoProfessor, Presenca
from app.db.session import get_db
from app.schemas import ChamadaIn, ChamadaOut, ObservacaoIn, ObservacaoOut
from app.security.scrubber import anonimizar
from app.services.alertas import reavaliar_alerta

router = APIRouter(tags=["Professor"])


@router.post("/chamadas", response_model=ChamadaOut, summary="Registra presença/falta do dia")
def registrar_chamada(payload: ChamadaIn, db: Session = Depends(get_db)) -> ChamadaOut:
    if not db.get(Aluno, payload.aluno_id):
        raise HTTPException(status_code=404, detail="aluno não encontrado")

    presenca = Presenca(
        aluno_id=payload.aluno_id,
        data=payload.data,
        presente=payload.presente,
        justificada=payload.justificada,
    )
    db.add(presenca)
    db.commit()
    db.refresh(presenca)

    criado, alerta = reavaliar_alerta(db, payload.aluno_id)
    return ChamadaOut(
        presenca_id=presenca.id,
        alerta_criado=criado,
        alerta_id=alerta.id if alerta else None,
    )


@router.post("/observacoes", response_model=ObservacaoOut, summary="Registra observação do professor")
def registrar_observacao(payload: ObservacaoIn, db: Session = Depends(get_db)) -> ObservacaoOut:
    if not db.get(Aluno, payload.aluno_id):
        raise HTTPException(status_code=404, detail="aluno não encontrado")
    # Observações vão para a família; removemos PII de terceiros por padrão.
    limpo = anonimizar(payload.texto).texto
    obs = ObservacaoProfessor(aluno_id=payload.aluno_id, autor=payload.autor, texto=limpo)
    db.add(obs)
    db.commit()
    db.refresh(obs)
    return ObservacaoOut.model_validate(obs)