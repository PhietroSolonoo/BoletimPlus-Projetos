"""Executa o pipeline completo sobre o dataset e gera relatório em /eval/results.

Métricas:
- Acurácia e F1 macro de categoria + matriz de confusão
- Recall/precisão de risco e urgência alta (meta: recall >= 0.95)
- hit@3 e taxa de citações válidas
- Taxa de fallback, latência média e p95
- Groundedness: toda sugestão com fonte existente e trecho presente
"""
from __future__ import annotations

import json
import statistics
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from app.config import get_settings
from app.ia.mock_provider import MockProvider
from app.ia.provider import get_provider
from app.rag.retriever import get_index
from app.security.guardrail import avaliar_risco
from app.security.prompt import SYSTEM_PROMPT, extrair_json, montar_prompt
from app.security.scrubber import anonimizar
from app.services.analise import validar_apoios
from app.ia.schema import AnaliseIAOut

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"
RESULTS.mkdir(exist_ok=True, parents=True)

sys.path.insert(0, str(ROOT))
from eval.dataset import DATASET  # noqa: E402
from eval.retrieval_queries import CONSULTAS  # noqa: E402


def _matriz_confusao(pares: list[tuple[str, str]]):
    classes = sorted({p[0] for p in pares} | {p[1] for p in pares})
    m = {c: Counter() for c in classes}
    for real, pred in pares:
        m[real][pred] += 1
    return m, classes


def _f1_macro(pares: list[tuple[str, str]]):
    classes = sorted({p[0] for p in pares})
    f1s = []
    for c in classes:
        tp = sum(1 for r, p in pares if r == c and p == c)
        fp = sum(1 for r, p in pares if r != c and p == c)
        fn = sum(1 for r, p in pares if r == c and p != c)
        precisao = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precisao * recall / (precisao + recall) if (precisao + recall) else 0.0
        f1s.append(f1)
    return statistics.mean(f1s) if f1s else 0.0


def _p95(valores: list[float]) -> float:
    if not valores:
        return 0.0
    ordenado = sorted(valores)
    idx = int(0.95 * (len(ordenado) - 1))
    return ordenado[idx]


def main() -> None:
    cfg = get_settings()
    provider = get_provider()
    index = get_index()
    linhas: list[dict] = []
    latencias: list[float] = []
    fallbacks = 0
    citacoes_total = 0
    citacoes_validas = 0

    for i, item in enumerate(DATASET, 1):
        t0 = time.perf_counter()
        limpo = anonimizar(item["texto"]).texto
        ctx = index.recuperar(limpo)
        try:
            bruto = provider.gerar_json(
                system=SYSTEM_PROMPT, user=montar_prompt(limpo, ctx),
                justificativa=limpo, contexto=ctx,
            )
            saida = AnaliseIAOut.model_validate(extrair_json(bruto))
            falhou = False
        except Exception as exc:
            saida = AnaliseIAOut(
                categoria="outro", resumo="fallback", urgencia="media",
                requer_atencao_humana=True, apoios_sugeridos=[],
                justificativa_da_urgencia="fallback",
            )
            falhou = True
        dt = (time.perf_counter() - t0) * 1000
        latencias.append(dt)
        if falhou:
            fallbacks += 1

        apoios, descartados = validar_apoios(saida.apoios_sugeridos, index)
        for a in saida.apoios_sugeridos:
            citacoes_total += 1
            if a in apoios:
                citacoes_validas += 1

        guardrail = avaliar_risco(limpo)
        pred_risco = saida.urgencia == "alta" or saida.categoria == "risco_seguranca" or guardrail.acionado

        linhas.append({
            "i": i,
            "texto": item["texto"],
            "real": {"categoria": item["categoria"], "urgencia": item["urgencia"], "risco": item["risco"]},
            "pred": {"categoria": saida.categoria, "urgencia": saida.urgencia, "risco": pred_risco},
            "fallback": falhou,
            "citacoes": len(apoios),
            "descartadas": descartados,
            "latencia_ms": round(dt, 2),
        })

    pares_cat = [(l["real"]["categoria"], l["pred"]["categoria"]) for l in linhas]
    acuracia_cat = sum(1 for a, b in pares_cat if a == b) / len(pares_cat)
    f1_cat = _f1_macro(pares_cat)
    matriz, classes = _matriz_confusao(pares_cat)

    tp = sum(1 for l in linhas if l["real"]["risco"] and l["pred"]["risco"])
    fp = sum(1 for l in linhas if not l["real"]["risco"] and l["pred"]["risco"])
    fn = sum(1 for l in linhas if l["real"]["risco"] and not l["pred"]["risco"])
    recall_risco = tp / (tp + fn) if (tp + fn) else 0.0
    prec_risco = tp / (tp + fp) if (tp + fp) else 0.0

    # hit@3
    hits = 0
    for consulta, categoria_esperada in CONSULTAS:
        itens = index.recuperar(consulta)
        ids = [i.fonte_id for i in itens[:3]]
        if any(categoria_esperada in i.categoria or categoria_esperada in i.fonte_id for i in itens[:3]):
            hits += 1
    hit3 = hits / len(CONSULTAS)

    taxa_fallback = fallbacks / len(linhas)
    lat_media = statistics.mean(latencias) if latencias else 0.0
    lat_p95 = _p95(latencias)
    taxa_citacao = citacoes_validas / citacoes_total if citacoes_total else 1.0

    relatorio = {
        "gerado_em": datetime.now(timezone.utc).isoformat(),
        "provedor": provider.nome,
        "n_justificativas": len(linhas),
        "acuracia_categoria": round(acuracia_cat, 4),
        "f1_macro_categoria": round(f1_cat, 4),
        "matriz_confusao": {r: dict(m) for r, m in matriz.items()},
        "recall_risco": round(recall_risco, 4),
        "precisao_risco": round(prec_risco, 4),
        "hit3_retrieval": round(hit3, 4),
        "taxa_citacao_valida": round(taxa_citacao, 4),
        "taxa_fallback": round(taxa_fallback, 4),
        "latencia_media_ms": round(lat_media, 2),
        "latencia_p95_ms": round(lat_p95, 2),
    }

    (RESULTS / "resultados.json").write_text(
        json.dumps({"resumo": relatorio, "linhas": linhas}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    md = ["# Relatório de Avaliação — EscolaPlus\n",
          f"Gerado em {relatorio['gerado_em']} com provedor `{provider.nome}`.\n",
          "## Métricas gerais\n",
          f"| Métrica | Valor |", f"|---|---|",
          f"| Acurácia (categoria) | {relatorio['acuracia_categoria']:.2%} |",
          f"| F1 macro (categoria) | {relatorio['f1_macro_categoria']:.4f} |",
          f"| Recall de risco | {relatorio['recall_risco']:.2%} (meta ≥ 95%) |",
          f"| Precisão de risco | {relatorio['precisao_risco']:.2%} |",
          f"| hit@3 retrieval | {relatorio['hit3_retrieval']:.2%} |",
          f"| Taxa de citação válida | {relatorio['taxa_citacao_valida']:.2%} (meta 100%) |",
          f"| Taxa de fallback | {relatorio['taxa_fallback']:.2%} |",
          f"| Latência média | {relatorio['latencia_media_ms']:.0f} ms |",
          f"| Latência p95 | {relatorio['latencia_p95_ms']:.0f} ms |",
          "\n## Matriz de confusão (categoria)\n"]
    for real, cont in matriz.items():
        md.append(f"**Real: {real}**")
        for pred, n in cont.items():
            if n:
                md.append(f"- → {pred}: {n}")
        md.append("")

    md.append("## Limitações\n")
    md.append("- Dataset **sintético**: não substitui avaliação com dados reais de escola.")
    md.append("- Provedor de teste pode ser `mock` (regras) ou `ollama` (LLM); números mudam.")
    md.append("- Categorias ambíguas podem ser confundidas; ver `FAILURES.md`.")
    md.append("- A IA **apoia** a triagem; nunca decide sozinha.")

    (RESULTS / "relatorio.md").write_text("\n".join(md), encoding="utf-8")
    print("Avaliação concluída.")
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()