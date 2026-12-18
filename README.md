<div align="center">

# Boletim Plus

**Acompanhamento escolar em tempo real: a família sabe da nota baixa e das faltas quando ainda dá tempo de agir.**

Professores registram notas e presenças, o sistema calcula médias e frequência, gera alertas automáticos e uma IA escreve uma orientação curta para os responsáveis.

![Java](https://img.shields.io/badge/Spring_Boot_4-6DB33F?style=for-the-badge&logo=springboot&logoColor=white)
![.NET](https://img.shields.io/badge/.NET_8-512BD4?style=for-the-badge&logo=dotnet&logoColor=white)
![React Native](https://img.shields.io/badge/Expo_/_React_Native-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Python](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Oracle](https://img.shields.io/badge/Oracle_23ai-F80000?style=for-the-badge&logo=oracle&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white)
![Azure](https://img.shields.io/badge/Azure_DevOps-0078D4?style=for-the-badge&logo=azuredevops&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

</div>

---

## Sobre o projeto

Em muitas escolas, o responsável só descobre a nota baixa ou o excesso de faltas no fim do bimestre, quando o boletim em papel chega e a recuperação já ficou difícil.

O **Boletim Plus** é um boletim digital que aproxima família e escola (conceito CitizenTech). O projeto foi desenvolvido na **Global Solution 2026/2 da FIAP**.

### Principais funcionalidades

- **Notas e frequência:** o professor lança avaliações e faz a chamada; o sistema calcula a média por aluno e disciplina e classifica a situação (aprovado, recuperação ou reprovado)
- **Alertas automáticos:** disciplina com média abaixo de 60 ou frequência abaixo de 75% vira um evento no RabbitMQ, e o consumidor decide quais responsáveis avisar
- **Orientação por IA:** uma LLM lê notas e frequência e escreve uma recomendação curta e clara para a família
- **Perfis de acesso:** diretor, professor, guardião e aluno, com JWT e conferência do dono do recurso em cada rota
- **Auditoria:** histórico de mudanças de status dos usuários no banco
- **Duas APIs equivalentes** (Java e .NET) que compartilham o mesmo banco e a mesma chave JWT
- **Pipeline de CI/CD** no Azure DevOps com deploy em Azure Container Instances

---

## Estrutura do monorepo

```text
boletim-plus/
├── api-java/       # API REST em Spring Boot 4 (Oracle, RabbitMQ, Spring AI + Ollama)
├── api-dotnet/     # API REST em ASP.NET Core Minimal API (.NET 8)
├── mobile/         # App Expo / React Native com Expo Router
├── database/       # Scripts Oracle (DDL, DML, PL/SQL) e MongoDB
├── devops-cloud/   # Dockerfiles, pipelines do Azure DevOps e scripts de deploy
└── ai-iot/         # EscolaPlus: triagem de justificativas com IA generativa + RAG (FastAPI)
```

| Módulo | O que é | Tecnologias | Docs |
|---|---|---|---|
| [`api-java`](api-java) | API do domínio escolar com segurança, mensageria e IA | Spring Boot 4.1, JPA, Spring Security + JWT, Spring AI (Ollama), RabbitMQ, Oracle | [README](api-java/README.MD) |
| [`api-dotnet`](api-dotnet) | Mesma API em .NET, com idempotência e rate limiting | ASP.NET Core Minimal API, JWT, health checks, xUnit, Oracle | [README](api-dotnet/README.MD) |
| [`mobile`](mobile/) | App para diretor, professor, responsável e aluno | Expo, React Native, Expo Router, TypeScript | [README](mobile/README.MD) |
| [`database`](database) | Modelo relacional com PL/SQL e modelo documental | Oracle (19 tabelas, funções, procedures, triggers, pacotes), MongoDB | [README](database/README.MD) |
| [`devops-cloud`](devops-cloud) | Esteira CI/CD e infraestrutura como script | Azure DevOps, ACR, ACI, Docker, Azure CLI | [README](devops-cloud/README.MD) |
| [`ai-iot`](ai-iot) | Triagem de justificativas de faltas com RAG, guardrail e decisão humana | FastAPI, Pydantic, RAG (FAISS opcional), Ollama, SQLite/Oracle | [README](ai-iot/README.md) |

---

## Arquitetura

```text
                       ┌───────────────────────┐
                       │  mobile/ (Expo / RN)  │
                       └───────────┬───────────┘
                                   │ HTTP + JWT (HS256, mesma chave nas duas APIs)
                 ┌─────────────────┴─────────────────┐
                 ▼                                   ▼
      ┌─────────────────────┐             ┌─────────────────────┐
      │  api-java/          │             │  api-dotnet/        │
      │  Spring Boot        │             │  ASP.NET Core       │
      └───┬─────────┬───────┘             └──────────┬──────────┘
          │         │                                │
          │         ├──► RabbitMQ (alertas de desempenho)
          │         └──► Ollama (análise do boletim por LLM)
          │ JDBC                                     │ ODP.NET
          ▼                                          ▼
      ┌──────────────────────────────────────────────────┐
      │  Oracle Database (scripts em database/)          │
      └──────────────────────────────────────────────────┘

  Deploy: devops-cloud/ (Azure DevOps -> ACR -> ACI)
  ai-iot/: serviço independente (FastAPI + RAG) com dados próprios
```

> `api-java` e `api-dotnet` expõem o mesmo domínio e aceitam o mesmo token. O app escolhe a API pelo seletor de servidor no login. O módulo `ai-iot` (EscolaPlus) é independente e tem seu próprio banco de exemplo.

---

## Como executar

Pré-requisitos gerais: Git e Docker com Docker Compose. Para rodar fora do Docker, JDK 21+ (Java), .NET SDK 8 (.NET), Node.js (mobile) e Python 3.12+ (ai-iot).

<details>
<summary><b>API Java (Oracle, RabbitMQ e Ollama via Docker Compose)</b></summary>

```bash
cd api-java
cp .env.example .env
# edite o .env e troque JWT_SECRET por uma chave de 32+ caracteres
docker compose up -d --build
```

Na primeira subida, o Oracle cria as tabelas (2 a 4 minutos) e o Ollama baixa o modelo `qwen2.5:1.5b` (cerca de 1 GB).
Swagger: `http://localhost:8080/swagger-ui.html`. Testes: `./gradlew test`.
</details>

<details>
<summary><b>API .NET</b></summary>

```bash
cd api-dotnet/src/BoletimPlus.Api
dotnet user-secrets set JWT_SECRET "<mesma-chave-da-api-java>"
dotnet user-secrets set ConnectionStrings:Oracle "User Id=SEU_USUARIO;Password=SUA_SENHA_AQUI;Data Source=localhost:1521/FREEPDB1"
dotnet run
```

Antes de subir, execute no Oracle os scripts `01_ddl.sql` e `02_dml.sql` de `database/`. A API não cria tabelas.
Swagger: `http://localhost:5134/swagger`. Testes: `dotnet test` na raiz do módulo.
</details>

<details>
<summary><b>App mobile</b></summary>

```bash
cd mobile
npm install
cp .env.example .env     # preencha as URLs das APIs
npx expo start
```

Sem nenhuma URL no `.env`, o app entra no modo Demonstração, com dados em memória.
</details>

<details>
<summary><b>Banco de dados</b></summary>

- **Oracle:** execute os scripts de `database/src/relational_db/` na ordem, de `00_drop.sql` a `09_relatorios.sql`.
- **MongoDB:** `mongosh < database/src/non_relational/01_setup.js` e depois `02_consultas.js`.
</details>

<details>
<summary><b>EscolaPlus (IA + RAG)</b></summary>

```bash
cd ai-iot
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # roda sem chaves: SQLite local e LLM em modo mock
python -m scripts.seed
uvicorn app.main:app --reload
```

Também roda com Docker: `docker compose up --build`.
</details>

<details>
<summary><b>CI/CD e deploy na Azure</b></summary>

Pipelines em `devops-cloud/java/azure-pipeline.yml` e `devops-cloud/dotnet/azure-pipeline.yml`. A infraestrutura é criada por `scripts/infra.sh` e o deploy por `deploy-aci-java.sh` e `deploy-aci-dotnet.sh`. As variáveis sensíveis ficam no Variable Group do Azure DevOps. Detalhes no [README do módulo](devops-cloud/README.MD).
</details>

---

## Demonstrações

- [API Java](https://youtu.be/UAx0XbjrH84)
- [App mobile consumindo a API](https://youtu.be/8NOZdNgO4Nk)

---

## Segurança

Nenhuma credencial real é versionada. As APIs leem tudo de variáveis de ambiente (`JWT_SECRET`, `DB_URL`, `DB_USER`, `DB_PASSWORD`, `ConnectionStrings__Oracle`), e cada módulo traz um `.env.example` com valores fictícios. Arquivos `.env` estão no `.gitignore`.

---

## Equipe

| Nome | RM |
|---|---|
| Gustavo Barrios de Araújo | 563358 |
| Phietro Solon Oliveira | 563842 |

**Turma 2TDSPW** · Análise e Desenvolvimento de Sistemas · [FIAP](https://www.fiap.com.br)
