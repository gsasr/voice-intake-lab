"""Cliente Ollama limitado a loopback, sem dependências adicionais."""
from __future__ import annotations

import http.client
import json

from ..config import Settings
from .extractor import ExtractionError
from .prompts import INSTRUCAO_SISTEMA


class OllamaLLMClient:
    """Implementa o contrato LLMClient com o Ollama da máquina local."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings.from_env()

    def complete(self, prompt: str) -> str:
        body = json.dumps({
            "model": self.settings.ollama_model,
            "messages": [
                {"role": "system", "content": INSTRUCAO_SISTEMA},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 256},
        })
        connection = http.client.HTTPConnection("127.0.0.1", self.settings.ollama_port, timeout=180)
        try:
            connection.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ExtractionError(f"Ollama local respondeu com HTTP {response.status}. Confira o modelo.")
            data = json.loads(response.read())
        except (OSError, http.client.HTTPException, ValueError) as exc:
            raise ExtractionError("Falha ao consultar o Ollama local. Confira o serviço e a porta.") from exc
        finally:
            connection.close()
        if data.get("done_reason") == "length":
            return ""  # aciona a correção e a validação da próxima tentativa
        content = data.get("message", {}).get("content")
        return content if isinstance(content, str) else ""
