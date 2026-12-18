# Diagrama da Arquitetura — EscolaPlus

O fluxo abaixo representa o microsserviço de IA (FastAPI) recebendo requisições do App Mobile (via API Java/.NET) e devolvendo as análises estruturadas.

```mermaid
flowchart TB
    subgraph Cliente
        APP[App Mobile]
        JAVA[API Java/.NET]
    end
    subgraph IA[Serviço de IA - FastAPI]
        API[Routers]
        SVC[analise.py]
        SCRUB[scrubber.py]
        RAG[rag/retriever]
        LLM[ia/provider]
        GUARD[guardrail.py]
    end
    DB[(SQLite demo / Oracle prod)]
    CORPUS[/data/rede_apoio/]

    APP --> JAVA
    JAVA --> API
    API --> DB
    API --> SVC
    SVC --> SCRUB --> RAG --> CORPUS
    SVC --> LLM
    SVC --> GUARD
    SVC --> DB