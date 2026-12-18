# Casos de falha e limitações

Este documento é uma análise honesta do que o sistema **não** faz bem.

## 1. Falsos negativos de risco (crítico)
**Sintoma:** relato implícito de violência sem palavras-chave ("ele não quer mais ir
à escola e chora quando chega em casa") pode não ser capturado pelo guardrail.
**Impacto:** um caso real pode não ser encaminhado para atenção humana.
**Mitigação:** (a) guardrail sensível de propósito — falsos positivos são aceitáveis;
(b) `requer_atencao_humana=true` sempre que urgência alta ou categoria risco;
(c) revisão humana obrigatória em todos os alertas; (d) a IA **nunca** decide.

## 2. Viés de vocabulário
**Sintoma:** famílias que usam linguagem informal ou regional podem ser mal classificadas.
**Impacto:** subrepresentação de certos grupos nas categorias corretas.
**Mitigação:** dataset sintético inclui variedade; em produção, revisar com dados reais.

## 3. Ambiguidade de categoria
**Sintoma:** "não temos dinheiro para o ônibus" pode ser transporte OU financeiro.
**Impacto:** sugestões de apoio podem ser parcialmente inadequadas.
**Mitigação:** retornar 2 apoios de categorias relacionadas quando score próximo.

## 4. Dependência do provedor de LLM
**Sintoma:** o Ollama pode falhar, expirar ou mudar de comportamento entre versões do modelo.
**Impacto:** análise indisponível.
**Mitigação:** fallback explícito (`fallback=true`), retry limitado e MockProvider
para demo offline.

## 5. Prompt injection
**Sintoma:** texto da família pode tentar manipular a classificação.
**Impacto:** categoria incorreta.
**Mitigação:** texto delimitado por tags, instrução explícita para ignorar ordens,
guardrail por palavras-chave independente do LLM, e teste `test_prompt_injection_*`.

## 6. Alucinação de fonte
**Sintoma:** LLM pode inventar `fonte_id` ou trecho.
**Impacto:** sugestão sem base real.
**Mitigação:** `validar_apoios` descarta citações cujo `fonte_id` não existe na base
ou cujo trecho não está no documento. Meta de citação válida: **100%**.

## 7. Dados sintéticos
**Sintoma:** a base RAG e o dataset são fictícios.
**Impacto:** métricas não representam desempenho real em escola brasileira.
**Mitigação:** substituir por documentos oficiais do território na implantação real.

## 8. Português informal e erros de digitação
**Sintoma:** "nao consegui leva ele na UBS hj" pode perder precisão.
**Impacto:** categoria `outro` por precaução.
**Mitigação:** normalização leve no scrubber; aceitar que `outro` é resposta segura
(encaminha para revisão humana).

## 9. Privacidade residual
**Sintoma:** scrubber cobre padrões comuns, mas nomes incomuns podem não estar na lista.
**Impacto:** vazamento residual de nome próprio.
**Mitigação:** API aceita `nomes_a_anonimizar` da família/professor, além do scrubber
automático; e o provedor recebe **apenas** o texto já anonimizado.

## 10. Limitações do próprio avaliador
**Sintoma:** métricas calculadas sobre dataset sintético rotulado por humanos.
**Impacto:** F1 pode ser otimista ou pessimista dependendo dos rótulos.
**Mitigação:** reportar matriz de confusão completa para inspeção humana.