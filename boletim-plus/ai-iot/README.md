# EscolaPlus — Acolhimento Escolar com IA

**FIAP · Global Solution 2026/2 · Disruptive Architectures: IoT, IoB & Generative IA**

## Integrantes

| RM | Nome completo | Turma |
|---|---|---|
| 563358 | Gustavo Barrios de Araújo | 2TDSPW |
| 563842 | Phietro Solon Oliveira | 2TDSPW |


## O problema

Alunos em risco de evasão costumam começar a faltar antes de qualquer sinal visível de abandono. Escolas reagem tarde; famílias não sabem o que foi registrado; e o primeiro contato costuma ser punitivo. O resultado é evasão silenciosa — que cresce mais entre famílias em vulnerabilidade social.

## Público beneficiado

- Alunos em risco de evasão
- Famílias
- Coordenação pedagógica

## A funcionalidade de IA

Triagem de justificativas com IA generativa + RAG: a coordenação recebe um resumo factual, categoria, urgência, indicação de apoio da rede (com fonte citada) e sinalização de risco. A decisão final é sempre humana.

## ODS

- **ODS 4** — Educação de qualidade
- **ODS 10** — Redução das desigualdades
- **ODS 11** — Cidades e comunidades sustentáveis (quando aplicável)
- **ODS 3** — Saúde e bem-estar (quando aplicável)

## Como a IA entra no fluxo (5 passos)

1. **Professor** faz a chamada → `POST /chamadas`.
2. **Regra determinística** detecta N faltas consecutivas → cria alerta (`aberto`).
3. **Família** vê o registro e envia justificativa → `POST /justificativas`.
4. **IA** (anonimização → RAG → LLM → guardrail) classifica, resume, sugere apoios com fonte → `POST /justificativas/{id}/analisar`.
5. **Coordenação** revisa e decide (`PATCH /alertas/{id}/encerrar`).

## Arquitetura

```mermaid
flowchart LR
    P[Professor] -->|POST /chamadas| API[FastAPI]
    F[Família] -->|POST /justificativas| API
    C[Coordenação] -->|GET /alertas, PATCH .../encerrar| API
    API --> DB[(SQLite / Oracle)]
    API --> SC[Scrubber PII]
    SC --> RAG[RAG: rede de apoio]
    RAG --> LLM[LLM Ollama / Mock]
    LLM --> VAL[Validação Pydantic]
    VAL --> GR[Guardrail de risco]
    GR --> DB
```

## Como executar

### Pré-requisitos

- **Python 3.12 ou superior.** O `numpy>=2.5` do `requirements.txt` não instala no Python 3.11 ou anterior.
- Git.
- Opcional: um Ollama local, para usar um LLM real. Sem ele, a API usa o provedor `mock` (regras, offline).

Prefere não instalar Python? Vá direto para [Rodar com Docker](#rodar-com-docker).

### 1. Instalar

```bash
git clone https://github.com/Gustavo-B-Araujo/gs-26-2-disruptive-architectures.git
cd gs-26-2-disruptive-architectures

python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Para usar embeddings densos (`sentence-transformers`) e índice FAISS, instale também os pacotes opcionais:

```bash
pip install -r requirements-rag.txt
```

Sem esses pacotes, o RAG usa um embedder por hashing, que roda offline.

### 2. Configurar

```bash
cp .env.example .env
```

O `.env` padrão já roda sem nenhuma chave: SQLite local e `LLM_PROVIDER=mock`. Para trocar o provedor, edite o `.env`:

| Provedor | Variáveis no `.env` |
|---|---|
| `mock` (padrão) | `LLM_PROVIDER=mock` |
| Ollama | `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_MODEL=llama3.1:8b` |

Para usar embeddings densos, defina `RAG_USE_SENTENCE_TRANSFORMERS=true` (exige o `requirements-rag.txt`).

> Nunca faça commit do `.env`. Ele já está no `.gitignore`.

### 3. Popular o banco com os casos de demonstração

> O seed apaga e recria o banco definido em `DATABASE_URL`.

```bash
python -m scripts.seed
```

Saída esperada:

```
Alunos:          6
Presenças:       18
Observações:     3
Justificativas:  6
Alertas:         3
Seed OK.
```

Opcional: pré-calcule o índice vetorial em `./.index` para acelerar o startup.

```bash
python -m scripts.build_index
```

### 4. Subir a API

```bash
uvicorn app.main:app --reload
```

| O quê | URL |
|---|---|
| Documentação interativa (Swagger) | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

O `/health` responde com o estado do banco, do RAG e o provedor de LLM em uso:

```json
{"status":"ok","database":"ok","rag":"ok","provedor_llm":"mock","documentos_rede_apoio":16,"chunks_indexados":39}
```

### 5. Testar o fluxo

Faça os passos pelo Swagger (`/docs`), na ordem do fluxo. O `aluno_id` é um uuid gerado pelo seed: copie um do campo `aluno_id` em `GET /alertas`.

1. `POST /chamadas`: registre faltas de um aluno. Três faltas seguidas abrem um alerta.
2. `GET /alertas`: veja os alertas abertos.
3. `POST /justificativas`: envie a justificativa da família.
4. `POST /justificativas/{id}/analisar`: dispare a análise de IA.
5. `GET /justificativas`: veja a triagem, com atenção humana primeiro.
6. `PATCH /alertas/{id}/encerrar`: registre a decisão da coordenação.
7. `GET /alunos/{id}/registros`: veja tudo que foi registrado sobre o aluno.

### 6. Rodar os testes

```bash
pytest -q
```

Os testes usam um SQLite temporário e o provedor `mock`. Eles não leem o seu banco nem chamam LLM externo.

### 7. Rodar a avaliação da IA

```bash
python -m eval.run_eval
```

O script roda o pipeline (anonimização → RAG → LLM → guardrail) sobre o dataset sintético. Ele grava o resultado em:

- `eval/results/relatorio.md`: métricas legíveis (acurácia, F1, recall de risco, hit@3, latência).
- `eval/results/resultados.json`: métricas e resultado por justificativa.

O provedor usado é o do `LLM_PROVIDER` no `.env`. Os casos de erro conhecidos estão em `eval/FAILURES.md`.

### Rodar com Docker

Pré-requisito: Docker com Compose v2.24 ou superior.

1. Opcional: crie o `.env` com `cp .env.example .env` para trocar o provedor de LLM. Sem `.env`, a API usa SQLite e o provedor `mock`.
2. Construa a imagem:

   ```bash
   docker compose build
   ```

3. Popule o banco com os casos de demonstração:

   ```bash
   docker compose run --rm api python -m scripts.seed
   ```

4. Suba a API:

   ```bash
   docker compose up -d
   ```

5. Abra http://localhost:8000/docs.

O banco e o índice vetorial ficam no volume `escolaplus-data`, e sobrevivem a `docker compose down`.

> `docker compose down -v` apaga o volume, com o banco e os registros feitos. Não dá para desfazer.

Para ver os logs, rode `docker compose logs -f api`.