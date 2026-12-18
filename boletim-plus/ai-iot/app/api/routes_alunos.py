from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AcaoCoordenacao, Alerta, Aluno, Justificativa, ObservacaoProfessor, Presenca
from app.db.session import get_db
from app.services.analise import apoios_da_analise

router = APIRouter(prefix="/alunos", tags=["Família"])


@router.get("/{aluno_id}/registros", summary="Transparência: tudo que foi registrado sobre o aluno")
def registros_do_aluno(aluno_id: str, db: Session = Depends(get_db)) -> dict:
    aluno = db.get(Aluno, aluno_id)
    if not aluno:
        raise HTTPException(status_code=404, detail="aluno não encontrado")

    presencas = db.scalars(
        select(Presenca).where(Presenca.aluno_id == aluno_id).order_by(Presenca.data)
    ).all()
    observacoes = db.scalars(
        select(ObservacaoProfessor).where(ObservacaoProfessor.aluno_id == aluno_id)
    ).all()
    alertas = db.scalars(select(Alerta).where(Alerta.aluno_id == aluno_id)).all()
    justificativas = db.scalars(
        select(Justificativa).where(Justificativa.aluno_id == aluno_id)
    ).all()
    acoes = db.scalars(
        select(AcaoCoordenacao).where(
            AcaoCoordenacao.alerta_id.in_([a.id for a in alertas] or [-1])
        )
    ).all()

    return {
        "aluno": {"id": aluno.id, "codigo_pseudonimo": aluno.codigo_pseudonimo, "turma": aluno.turma},
        "presencas": [
            {"id": p.id, "data": p.data.isoformat(), "presente": p.presente, "justificada": p.justificada}
            for p in presencas
        ],
        "observacoes": [
            {"id": o.id, "autor": o.autor, "texto": o.texto, "criado_em": o.criado_em.isoformat()}
            for o in observacoes
        ],
        "alertas": [
            {"id": a.id, "status": a.status, "motivo": a.motivo, "criado_em": a.criado_em.isoformat()}
            for a in alertas
        ],
        "justificativas": [
            {
                "id": j.id,
                "texto_anonimizado": j.texto_anonimizado,
                "criado_em": j.criado_em.isoformat(),
                "analise": None
                if not j.analise
                else {
                    "categoria": j.analise.categoria,
                    "resumo": j.analise.resumo,
                    "urgencia": j.analise.urgencia,
                    "requer_atencao_humana": j.analise.requer_atencao_humana,
                    "apoios_sugeridos": apoios_da_analise(j.analise),
                },
            }
            for j in justificativas
        ],
        "acoes_coordenacao": [
            {"id": a.id, "alerta_id": a.alerta_id, "acao": a.acao, "observacao": a.observacao}
            for a in acoes
        ],
    }