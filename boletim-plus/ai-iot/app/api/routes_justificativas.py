from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Alerta, Aluno, Justificativa
from app.db.session import get_db
from app.schemas import JustificativaIn, JustificativaOut
from app.security.scrubber import anonimizar
from app.services.analise import analisar_justificativa, apoios_da_analise

router = APIRouter(prefix="/justificativas", tags=["Família"])

_RANK_URGENCIA = {"alta": 3, "media": 2, "baixa": 1}


def _serializar(j: Justificativa) -> JustificativaOut:
    analise = None
    if j.analise:
        analise = {
            "id": j.analise.id,
            "categoria": j.analise.categoria,
            "resumo": j.analise.resumo,
            "urgencia": j.analise.urgencia,
            "requer_atencao_humana": j.analise.requer_atencao_humana,
            "justificativa_da_urgencia": j.analise.justificativa_da_urgencia,
            "apoios_sugeridos": apoios_da_analise(j.analise),
            "fallback": j.analise.fallback,
            "guardrail_acionado": j.analise.guardrail_acionado,
            "provedor": j.analise.provedor,
            "latencia_ms": j.analise.latencia_ms,
        }
    return JustificativaOut(
        id=j.id,
        aluno_id=j.aluno_id,
        alerta_id=j.alerta_id,
        texto_anonimizado=j.texto_anonimizado,
        criado_em=j.criado_em,
        analise=analise,
    )


@router.post("", response_model=JustificativaOut, summary="Família envia justificativa (texto é anonimizado na entrada)")
def criar_justificativa(payload: JustificativaIn, db: Session = Depends(get_db)) -> JustificativaOut:
    if not db.get(Aluno, payload.aluno_id):
        raise HTTPException(status_code=404, detail="aluno não encontrado")
    if payload.alerta_id and not db.get(Alerta, payload.alerta_id):
        raise HTTPException(status_code=404, detail="alerta não encontrado")

    limpo = anonimizar(payload.texto, nomes_aluno=payload.nomes_a_anonimizar).texto
    j = Justificativa(aluno_id=payload.aluno_id, alerta_id=payload.alerta_id, texto_anonimizado=limpo)
    db.add(j)
    db.commit()
    db.refresh(j)
    return _serializar(j)


@router.post("/{justificativa_id}/analisar", response_model=JustificativaOut, summary="Dispara a análise de IA")
def analisar(justificativa_id: int, db: Session = Depends(get_db)) -> JustificativaOut:
    j = db.get(Justificativa, justificativa_id)
    if not j:
        raise HTTPException(status_code=404, detail="justificativa não encontrada")
    analisar_justificativa(db, j)
    db.refresh(j)
    return _serializar(j)


@router.get("", response_model=list[JustificativaOut], summary="Triagem: atenção humana primeiro")
def listar(ordenar: str = "recentes", db: Session = Depends(get_db)) -> list[JustificativaOut]:
    itens = db.scalars(select(Justificativa)).all()
    if ordenar == "urgencia":
        def chave(j: Justificativa):
            urg = j.analise.urgencia if j.analise else "baixa"
            return (
                1 if (j.analise and j.analise.requer_atencao_humana) else 0,
                _RANK_URGENCIA.get(urg, 0),
                j.criado_em,
            )
        itens = sorted(itens, key=chave, reverse=True)
    else:
        itens = sorted(itens, key=lambda j: j.criado_em, reverse=True)
    return [_serializar(j) for j in itens]