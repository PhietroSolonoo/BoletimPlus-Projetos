
"""Orquestração da análise: anonimizar -> recuperar -> LLM -> validar -> guardrail -> persistir."""
from __future__ import annotations

import json
import logging
import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import AnaliseIA, Justificativa
from app.ia.provider import LLMProvider, get_provider
from app.ia.schema import AnaliseIAOut, ApoioSugerido, ContextoItem
from app.rag.retriever import RedeApoioIndex, get_index
from app.security.guardrail import avaliar_risco
from app.security.prompt import SYSTEM_PROMPT, extrair_json, montar_prompt
from app.security.scrubber import anonimizar

logger = logging.getLogger(__name__)

MENSAGEM_FALLBACK = (
    "Análise automática indisponível. Encaminhado para revisão humana da coordenação."
)


def _resultado_fallback() -> AnaliseIAOut:
    return AnaliseIAOut(
        categoria="outro",
        resumo=MENSAGEM_FALLBACK,
        urgencia="media",
        requer_atencao_humana=True,
        apoios_sugeridos=[],
        justificativa_da_urgencia="Não foi possível avaliar automaticamente o relato.",
    )


def validar_apoios(
    apoios: list[ApoioSugerido], index: RedeApoioIndex
) -> tuple[list[ApoioSugerido], int]:
    """Descarta citações sem fonte existente ou trecho comprovado."""
    validos: list[ApoioSugerido] = []
    descartados = 0

    for apoio in apoios:
        if index.documento_existe(apoio.fonte_id) and index.trecho_pertence(
            apoio.fonte_id, apoio.trecho_fonte
        ):
            validos.append(apoio)
        else:
            descartados += 1

    return validos, descartados


def _chamar_com_retry(
    provider: LLMProvider,
    system: str,
    user: str,
    justificativa: str,
    contexto: list[ContextoItem],
) -> str:
    cfg = get_settings()
    ultimo_erro: Exception | None = None

    for tentativa in range(cfg.llm_max_retries + 1):
        try:
            return provider.gerar_json(
                system=system,
                user=user,
                justificativa=justificativa,
                contexto=contexto,
            )
        except Exception as exc:
            ultimo_erro = exc
            logger.warning(
                "Falha na chamada ao provedor %s (tentativa %s/%s): %s",
                provider.nome,
                tentativa + 1,
                cfg.llm_max_retries + 1,
                type(exc).__name__,
            )

    raise RuntimeError(
        f"Falha do provedor após {cfg.llm_max_retries + 1} tentativas."
    ) from ultimo_erro


def analisar_justificativa(
    db: Session,
    justificativa: Justificativa,
    *,
    provider: LLMProvider | None = None,
    index: RedeApoioIndex | None = None,
) -> AnaliseIA:
    inicio = time.perf_counter()

    fallback = False
    erro: str | None = None
    descartados = 0
    contexto: list[ContextoItem] = []
    saida = _resultado_fallback()

    try:
        # Inicialização dos componentes.
        provider = provider or get_provider()
        index = index or get_index()

        # Defesa em profundidade: anonimiza novamente antes do processamento.
        texto = anonimizar(justificativa.texto_anonimizado).texto

        # Recuperação do contexto e construção do prompt.
        contexto = index.recuperar(texto)
        user = montar_prompt(texto, contexto)

        # Chamada ao modelo e validação estruturada.
        bruto = _chamar_com_retry(
            provider,
            SYSTEM_PROMPT,
            user,
            texto,
            contexto,
        )
        saida = AnaliseIAOut.model_validate(extrair_json(bruto))

    except Exception as exc:
        fallback = True
        erro = f"Falha na análise automática: {type(exc).__name__}"
        logger.exception("Análise automática indisponível.")

    # O guardrail é executado independentemente do sucesso da IA.
    try:
        texto_guardrail = anonimizar(
            getattr(justificativa, "texto_anonimizado", "") or ""
        ).texto
        guardrail = avaliar_risco(texto_guardrail)
    except Exception:
        logger.exception("Falha na execução do guardrail.")
        # Falha no mecanismo de segurança exige revisão humana.
        from types import SimpleNamespace
        guardrail = SimpleNamespace(acionado=True)

    # A validação das fontes só ocorre se o índice estiver disponível.
    if index is not None and not fallback:
        try:
            apoios, descartados = validar_apoios(
                saida.apoios_sugeridos, index
            )
        except Exception:
            logger.exception("Falha na validação das fontes RAG.")
            apoios = []
            descartados = len(saida.apoios_sugeridos)
            fallback = True
            saida = _resultado_fallback()
    else:
        apoios = []
        if saida.apoios_sugeridos:
            descartados = len(saida.apoios_sugeridos)

    requer_atencao = (
        saida.requer_atencao_humana or guardrail.acionado or fallback
    )

    latencia_ms = round((time.perf_counter() - inicio) * 1000, 2)

    existente = db.scalars(
        select(AnaliseIA).where(
            AnaliseIA.justificativa_id == justificativa.id
        )
    ).first()

    dados = dict(
        categoria=saida.categoria,
        resumo=saida.resumo,
        urgencia=saida.urgencia,
        requer_atencao_humana=requer_atencao,
        justificativa_da_urgencia=saida.justificativa_da_urgencia,
        apoios_json=json.dumps(
            [a.model_dump() for a in apoios],
            ensure_ascii=False,
        ),
        guardrail_acionado=guardrail.acionado,
        fallback=fallback,
        citacoes_descartadas=descartados,
        erro=erro,
        latencia_ms=latencia_ms,
        provedor=provider.nome if provider is not None else "indisponivel",
    )

    try:
        if existente:
            for chave, valor in dados.items():
                setattr(existente, chave, valor)
            analise = existente
        else:
            analise = AnaliseIA(
                justificativa_id=justificativa.id,
                **dados,
            )
            db.add(analise)

        db.commit()
        db.refresh(analise)
        return analise

    except Exception:
        db.rollback()
        logger.exception("Falha ao persistir a análise da justificativa.")
        raise


def apoios_da_analise(analise: AnaliseIA) -> list[dict]:
    try:
        return json.loads(analise.apoios_json or "[]")
    except (json.JSONDecodeError, TypeError):
        return []
