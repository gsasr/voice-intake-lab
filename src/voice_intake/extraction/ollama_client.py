"""Cliente Ollama limitado a loopback, sem dependências adicionais."""
from __future__ import annotations

import http.client
import json

from ..config import Settings
from .extractor import ExtractionError
from .prompts import INSTRUCAO_SISTEMA


def _grammar_schema(schema: dict) -> dict:
    """Approximate the nonblank pattern for Ollama's generation grammar."""
    projected = dict(schema)
    if projected.get("pattern") == r"\S":
        projected.pop("pattern")
        projected["minLength"] = max(1, projected.get("minLength", 0))
    if "properties" in projected:
        projected["properties"] = {
            name: _grammar_schema(field) for name, field in projected["properties"].items()
        }
    if isinstance(projected.get("items"), dict):
        projected["items"] = _grammar_schema(projected["items"])
    return projected


class OllamaLLMClient:
    """Implementa o contrato LLMClient com o Ollama da máquina local."""

    def __init__(self, settings: Settings | None = None, *, schema: dict | None = None) -> None:
        self.settings = settings or Settings.from_env()
        self.schema = _grammar_schema(schema) if schema is not None else None

    def complete(self, prompt: str) -> str:
        status, data = self._chat(prompt, self.schema if self.schema is not None else "json")
        if status == 400 and self.schema is not None:
            # A gramática do Ollama implementa um subconjunto do JSON Schema.
            # O extrator continua validando o contrato inteiro após o fallback.
            status, data = self._chat(prompt, "json")
            if status == 200:
                self.schema = None
        if status != 200:
            raise ExtractionError(f"Ollama local respondeu com HTTP {status}. Confira o modelo.")
        if not isinstance(data, dict):
            raise ExtractionError("Ollama local retornou uma resposta inesperada.")
        if data.get("done_reason") == "length":
            return ""
        message = data.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        return content if isinstance(content, str) else ""

    def _chat(self, prompt: str, output_format: dict | str) -> tuple[int, object]:
        body = json.dumps({
            "model": self.settings.ollama_model,
            "messages": [
                {"role": "system", "content": INSTRUCAO_SISTEMA},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "format": output_format,
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 256},
        })
        connection = http.client.HTTPConnection("127.0.0.1", self.settings.ollama_port, timeout=180)
        try:
            connection.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            return response.status, json.loads(response.read()) if response.status == 200 else None
        except (OSError, http.client.HTTPException, ValueError) as exc:
            raise ExtractionError("Falha ao consultar o Ollama local. Confira o serviço e a porta.") from exc
        finally:
            connection.close()
