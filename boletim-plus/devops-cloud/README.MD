# Boletim Plus — DevOps Tools & Cloud Computing

**Global Solution 2026/2 · CitizenTech**  
Plataforma de acompanhamento escolar em tempo real com APIs em **Java (Spring Boot)** e **.NET (ASP.NET Core)**, banco **Oracle Database Free 23ai**, mensageria **RabbitMQ**, IA local com **Ollama** e esteira completa de **CI/CD no Azure DevOps** com deploy em **Azure Container Instances (ACI)**.

## Integrantes

| Nome | RM |
| --- | --- |
| Gustavo Barrios de Araújo | 563358 |
| Phietro Solon Oliveira | 563842 |

---

## 1. Problema e Conceito CitizenTech

Em diversas escolas, os responsáveis só ficam sabendo de notas baixas ou excesso de faltas no fim do bimestre, quando o boletim em papel é entregue e a recuperação já ficou difícil.

O **Boletim Plus** aplica o conceito **CitizenTech** ao aproximar família e escola por meio da tecnologia:

- **Acompanhamento em tempo real**: professores registram notas e frequências diretamente na plataforma, eliminando a dependência do papel e de reuniões presenciais tardias.
- **Alertas automáticos e assíncronos**: sempre que uma disciplina entra em atenção (`média < 60` ou `frequência < 75%`), um evento é publicado no **RabbitMQ** e processado de forma assíncrona para identificar os responsáveis vinculados.
- **Orientação acessível às famílias**: uma LLM local (**Ollama — `qwen2.5:1.5b`**) analisa o desempenho do aluno e gera uma recomendação curta e clara para os responsáveis.
- **Auditoria e segurança**: autenticação via **JWT (HS256)** compartilhado entre as APIs Java e .NET, com controle de acesso por papéis (`DIRETOR`, `PROFESSOR`, `GUARDIAO`, `ALUNO`) e histórico de alterações no banco Oracle.

Repositório do aplicativo mobile que consome a solução: <https://github.com/Gustavo-B-Araujo/gs-26-2-mobile-application-development>

---

## 2. Diagrama de Macro Arquitetura

:::mermaid
graph TB
    subgraph "Azure DevOps (RM563842 / EscolaPlus)"
        BOARDS["Azure Boards<br/>Work Items"]
        REPOS["Azure Repos<br/>Branch main protegida via PR"]
        CI_JAVA["CI - Java (YAML)<br/>gradlew test + Docker + drop"]
        CI_DOTNET["CI - DotNet (YAML)<br/>dotnet test + Docker + drop"]
        CD_JAVA["CD Java (Release)<br/>deploy-aci-java.sh"]
        CD_DOTNET["CD - DotNet (Release)<br/>deploy-aci-dotnet.sh"]

        BOARDS -->|vincula| REPOS
        REPOS -->|merge na main| CI_JAVA
        REPOS -->|merge na main| CI_DOTNET
        CI_JAVA -->|artifact drop| CD_JAVA
        CI_DOTNET -->|artifact drop| CD_DOTNET
    end

    subgraph "Azure Cloud - rg-boletimplus-gs (chilecentral)"
        ACR["ACR<br/>acrboletimplusrm563842.azurecr.io"]
        ACI_JAVA["ACI aci-api-java-boletimplus - 3 vCPU<br/>API Java :8080 + RabbitMQ + Ollama qwen2.5:1.5b"]
        ACI_DOTNET["ACI aci-api-dotnet-boletimplus - 1 vCPU<br/>API .NET :8080 - JWT HS256"]
        ACI_ORACLE["ACI aci-oracle-boletimplus - 2 vCPU<br/>Oracle Database Free 23ai :1521 - FREEPDB1"]

        ACR -->|pull imagens| ACI_JAVA
        ACR -->|pull imagem| ACI_DOTNET
        ACR -->|pull imagem| ACI_ORACLE
        ACI_JAVA -->|JDBC| ACI_ORACLE
        ACI_DOTNET -->|ODP.NET| ACI_ORACLE
    end

    CLIENT["App Mobile / Browser / Swagger"] -->|HTTP :8080| ACI_JAVA
    CLIENT -->|HTTP :8080| ACI_DOTNET

    CI_JAVA -->|docker push| ACR
    CI_DOTNET -->|docker push| ACR
    CD_JAVA -->|Azure CLI| ACI_JAVA
    CD_DOTNET -->|Azure CLI| ACI_DOTNET
:::

### Legenda e Fluxo de Funcionamento

1. **Planejamento e Controle de Versão (`Azure Boards` + `Azure Repos`)**: toda tarefa é registrada como Work Item no Boards e desenvolvida em branch secundária. A branch `main` é protegida por políticas que exigem Pull Request, aprovação de revisor e Work Item vinculado.
2. **Integração Contínua (`CI - Java` e `CI - DotNet`)**: após o merge na `main`, os pipelines YAML executam os testes automatizados (`./gradlew test` e `dotnet test`), geram as imagens Docker a partir dos `Dockerfile`s, fazem push no **Azure Container Registry (`acrboletimplusrm563842.azurecr.io`)** e publicam o artefato `drop`.
3. **Entrega Contínua (`CD Java` e `CD - DotNet`)**: as Classic Releases são disparadas automaticamente com o novo artefato `drop` e executam os scripts Azure CLI (`deploy-aci-java.sh` e `deploy-aci-dotnet.sh`) para provisionar e atualizar os containers na Azure.
4. **Camada de Aplicação e IA (`rg-boletimplus-gs` / `chilecentral`)**:
   - **`aci-api-java-boletimplus` (3 vCPU / 5.5 GB)**: Container Group contendo a API **Java Spring Boot** (`:8080`), o broker **RabbitMQ** (`:5672` / `:15672`) e o servidor **Ollama** (`:11434`) com o modelo `qwen2.5:1.5b`.
   - **`aci-api-dotnet-boletimplus` (1 vCPU / 1.5 GB)**: Container com a API **.NET (ASP.NET Core)** (`:8080`), compartilhando o mesmo banco Oracle e a mesma chave JWT (`HS256`).
5. **Camada de Persistência (`aci-oracle-boletimplus`)**: instância dedicada do **Oracle Database Free 23ai** (2 vCPU / 4 GB) armazenando os dados acadêmicos, vínculos de responsáveis, alertas e auditoria.

---

## 3. Endpoints em Produção (Azure Cloud)

| Serviço | URL / Endereço |
| --- | --- |
| **API Java — Swagger UI** | <http://api-java-boletimplus-rm563842.chilecentral.azurecontainer.io:8080/swagger-ui.html> |
| **API .NET — Swagger UI** | <http://api-dotnet-boletimplus-rm563842.chilecentral.azurecontainer.io:8080/swagger> |
| **Oracle Database 23ai** | `oracle-boletimplus-rm563842.chilecentral.azurecontainer.io:1521` (Service: `FREEPDB1`) |

---

## 4. Estrutura do Repositório

```text
.
├── README.MD
├── java/
│   ├── azure-pipeline.yml            # Pipeline YAML de CI da API Java
│   ├── dockerfiles/
│   │   └── Dockerfile.java           # Build multi-stage (Gradle + JRE)
│   ├── docker/
│   │   └── oracle-init/              # Scripts SQL/Shell de inicialização do Oracle
│   ├── scripts/
│   │   └── deploy-aci-java.sh        # Script Azure CLI de deploy do Container Group Java
│   └── src/                          # Código-fonte Spring Boot e testes automatizados
└── dotnet/
    ├── azure-pipeline.yml            # Pipeline YAML de CI da API .NET
    ├── dockerfiles/
    │   └── Dockerfile.dotnet         # Build multi-stage (.NET SDK + ASP.NET Runtime)
    ├── scripts/
    │   └── deploy-aci-dotnet.sh      # Script Azure CLI de deploy da ACI .NET
    └── ...                           # Código-fonte ASP.NET Core e testes automatizados
```

---

## 5. Esteira DevOps no Azure DevOps

- **Organização / Projeto**: `https://dev.azure.com/RM563842/EscolaPlus` (projeto privado, processo Scrum).
- **Políticas da Branch `main`**:
  - Mínimo de `1` revisor obrigatório (com permissão para o autor aprovar quando necessário).
  - Vinculação obrigatória de **Work Item** do Azure Boards.
  - Revisor incluído automaticamente no Pull Request.
- **Service Connections**:
  - `sc-azure-boletimplus` (Azure Resource Manager via Workload Identity Federation, escopo no Resource Group `rg-boletimplus-gs`).
  - `sc-acr-boletimplus` (Docker Registry / ACR `acrboletimplusrm563842` via Workload Identity Federation).
- **Pipelines CI (YAML)**:
  - `CI - Java` (`/java/azure-pipeline.yml`): executa `./gradlew test`, publica resultados JUnit, faz build/push da imagem no ACR e gera o artefato `drop`.
  - `CI - DotNet` (`/dotnet/azure-pipeline.yml`): executa `dotnet test`, publica resultados de teste, faz build/push da imagem no ACR e gera o artefato `drop`.
- **Pipelines CD (Classic Releases)**:
  - `CD Java` e `CD - DotNet`: utilizam o Variable Group `vg-boletimplus` e executam a task **Azure CLI** com os scripts `deploy-aci-java.sh` e `deploy-aci-dotnet.sh` a cada novo artefato `drop`.

---

## 6. Segurança e Variáveis de Ambiente

Nenhuma credencial ou segredo é salvo em texto claro no código-fonte. As variáveis sensíveis ficam armazenadas de forma cifrada no **Variable Group `vg-boletimplus`** no Azure DevOps Library e são injetadas apenas no momento do deploy:

| Variável | Descrição |
| --- | --- |
| `RM` | Identificador do aluno utilizado na nomenclatura dos recursos (`rm563842`) |
| `RG` | Resource Group na Azure (`rg-boletimplus-gs`) |
| `LOCATION` | Região dos recursos na Azure (`chilecentral`) |
| `ACR_LOGIN_SERVER` / `ACR_USERNAME` / `ACR_PASSWORD` | Acesso ao Azure Container Registry (segredo protegido) |
| `DB_HOST` / `DB_USER` / `DB_PASSWORD` | Conexão com o Oracle 23ai na Azure (senha protegida) |
| `JWT_SECRET` | Chave HS256 compartilhada entre a API Java e a API .NET (segredo protegido) |

---

## 7. Usuários de Demonstração (Base Inicial)

Senha padrão dos usuários de demonstração carregados na base inicial: `123456`.

| CPF | Papel | Uso em testes |
| --- | --- | --- |
| `12345678900` | `DIRETOR` | Acesso administrativo completo (CRUD de usuários, vínculos, disciplinas e boletins) |
| `12345678901` | `PROFESSOR` | Lançamento de notas e frequências |
| `12345678903` | `GUARDIAO` | Consulta de boletins, alertas e análise com IA |
| `12345678904` | `ALUNO` | Consulta do próprio boletim |

---

## 8. Declaração de Uso de Inteligência Artificial

- **IA embarcada na solução**: o projeto utiliza o servidor **Ollama** executando o modelo **`qwen2.5:1.5b`** integrado via **Spring AI (`ChatClient`)** para gerar orientações pedagógicas às famílias a partir das notas e frequência do aluno.
- **IA no apoio ao desenvolvimento**: ferramentas de IA generativa foram utilizadas como apoio na revisão de documentação, organização de scripts de automação e validação da esteira DevOps.