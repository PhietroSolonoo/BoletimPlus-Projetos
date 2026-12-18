# Relatório de Avaliação — EscolaPlus

Gerado em 2026-11-20T01:54:33.688928+00:00 com provedor `mock`.

## Métricas gerais

| Métrica | Valor |
|---|---|
| Acurácia (categoria) | 88.00% |
| F1 macro (categoria) | 0.8801 |
| Recall de risco | 63.64% (meta ≥ 95%) |
| Precisão de risco | 100.00% |
| hit@3 retrieval | 65.00% |
| Taxa de citação válida | 100.00% (meta 100%) |
| Taxa de fallback | 0.00% |
| Latência média | 0 ms |
| Latência p95 | 0 ms |

## Matriz de confusão (categoria)

**Real: escolar**
- → outro: 1
- → escolar: 3

**Real: familiar_social**
- → familiar_social: 3
- → outro: 3
- → saude: 1

**Real: financeiro**
- → financeiro: 5

**Real: outro**
- → outro: 5

**Real: risco_seguranca**
- → risco_seguranca: 7

**Real: saude**
- → saude: 11
- → outro: 1

**Real: sem_justificativa_clara**
- → sem_justificativa_clara: 3

**Real: transporte**
- → transporte: 7

## Limitações

- Dataset **sintético**: não substitui avaliação com dados reais de escola.
- Provedor de teste pode ser `mock` (regras) ou `ollama` (LLM); números mudam.
- Categorias ambíguas podem ser confundidas; ver `FAILURES.md`.
- A IA **apoia** a triagem; nunca decide sozinha.