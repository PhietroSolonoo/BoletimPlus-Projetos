# Uso de IA generativa na construção deste projeto

## Ferramentas utilizadas

- **Assistentes de IA (ChatGPT / Claude)** — apoio à estruturação, revisão de código, explicação de erros e redação inicial de documentação.
- **GitHub Copilot / Autocomplete** — não utilizado no código final.

## Para quê foi utilizado (O que a IA ajudou a fazer)

- Esclarecer dúvidas de Pydantic v2 e `model_validator`.
- Sugerir estrutura de testes unitários e de integração com `pytest`.
- Revisar a gramática e clareza do português nos arquivos README e docs.
- Explicar conceitos de RAG, chunking e busca vetorial.
- Auxiliar na configuração do ambiente no Windows (resolução de erros de compilação do NumPy no Python 3.14).
- Ajudar a debugar erros iniciais de importação do `pytest` e caminhos de pastas (`ModuleNotFoundError`).

## O que foi feito por humanos (Contribuição real da equipe)

**Desenvolvimento e Código:**
- Implementação de toda a lógica de rotas no FastAPI (`app/api/`).
- Criação e ajuste dos modelos relacionais SQLAlchemy e das regras de negócio no SQLite.
- Desenvolvimento da lógica de segurança (Scrubber de PII, Guardrail de risco e validação de citações).
- Escrita e refatoração do MockProvider (classificador por regras) para garantir testes offline.
- Correção de bugs reais encontrados durante os testes (ex: ajuste do fuso horário na contagem de fim de semana, adição de termos faltantes no guardrail de fome e ajuste fino do limiar do RAG).
- Configuração do ambiente virtual (venv), resolução de incompatibilidades de bibliotecas no Windows e gestão de dependências.

**Dados e Testes:**
- Leitura, interpretação e estruturação da base de dados sintética (Seed de 6 casos) a partir da especificação.
- Criação, curadoria e formatação dos 16 documentos fictícios da rede de apoio em Markdown.
- Execução, depuração e validação da suíte de testes manuais (chegando a 49 testes passando).
- Execução do script de avaliação e análise crítica das métricas obtidas.

**Gestão e Documentação:**
- Leitura profunda do PDF da Global Solution e da spec (`PAPEL.txt`) para garantir que todos os requisitos e ODS fossem atendidos.
- Decisões arquiteturais (justificativa do uso de RAG em vez de fine-tuning, escolha do SQLite para a demo, integração via REST com o Java).
- Estruturação e escrita do README principal, do diagrama de arquitetura e das diretrizes de integração com a equipe de Java/.NET e Mobile.

## O que **não** foi feito

- A IA não foi usada para gerar dados reais de alunos.
- Nenhuma credencial real (senhas, chaves de API) foi digitada em assistentes.
- A IA não executou o pipeline de produção ou os testes no lugar da equipe.
- Nenhuma decisão de arquitetura ou de segurança foi delegada à IA de forma cega; tudo foi revisado e aplicado pelo grupo.