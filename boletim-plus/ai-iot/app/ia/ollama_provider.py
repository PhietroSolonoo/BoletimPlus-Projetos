
from __future__ import annotations

import httpx

from app.config import get_settings
from app.ia.provider import LLMProvider
from app.ia.schema import ContextoItem


class OllamaProvider(LLMProvider):
    """Provedor de IA local usando Ollama."""

    nome = "ollama"

    def __init__(self) -> None:
        self._cfg = get_settings()
        self._url = (
            f"{self._cfg.ollama_base_url.rstrip('/')}/api/generate"
        )

    def gerar_json(
        self,
        *,
        system: str,
        user: str,
        justificativa: str,
        contexto: list[ContextoItem],
    ) -> str:
        payload = {
            "model": self._cfg.ollama_model,
            "system": system,
            "prompt": user,
            "format": "json",
            "stream": False,
            "options": {
                "temperature": 0.2,
            },
        }

        try:
            with httpx.Client(
                timeout=self._cfg.llm_timeout_s
            ) as client:
                resp = client.post(self._url, json=payload)
                resp.raise_for_status()

        except httpx.TimeoutException as exc:
            raise RuntimeError(
                "O Ollama excedeu o tempo limite de resposta."
            ) from exc

        except httpx.ConnectError as exc:
            raise RuntimeError(
                "Não foi possível conectar ao Ollama. "
                "Verifique se o serviço está em execução."
            ) from exc

        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"O Ollama retornou erro HTTP "
                f"{exc.response.status_code}."
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Falha na comunicação com o Ollama."
            ) from exc

        try:
            dados = resp.json()
        except ValueError as exc:
            raise ValueError(
                "O Ollama retornou uma resposta que não é JSON válido."
            ) from exc

        resposta = dados.get("response")

        if not isinstance(resposta, str) or not resposta.strip():
            raise ValueError(
                "O Ollama retornou uma resposta vazia ou inválida."
            )

        return resposta.strip()
