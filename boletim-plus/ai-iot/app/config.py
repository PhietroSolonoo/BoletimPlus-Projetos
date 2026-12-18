"""Configuração central. Tudo vem de variáveis de ambiente (.env) — nenhum segredo no código."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./escolaplus.db"

    # Regra de faltas: N faltas consecutivas não justificadas geram alerta.
    faltas_limite: int = 3

    # Provedor de IA generativa
    llm_provider: str = "mock"  # mock | ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    llm_timeout_s: float = 20.0
    llm_max_retries: int = 2

    # RAG
    rag_top_k: int = 4
    rag_min_score: float = 0.15  # Limiar ajustado para o HashingEmbedder offline
    rag_use_sentence_transformers: bool = False
    rag_index_dir: str = "./.index"

    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Cache evita reler o .env a cada requisição (e facilita override em testes)."""
    return Settings()