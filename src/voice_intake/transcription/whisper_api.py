"""Backend de transcricao pela API hospedada do Whisper."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ..config import Settings
from .base import TranscriptionBackend, TranscriptionError

logger = logging.getLogger(__name__)


class WhisperAPIBackend(TranscriptionBackend):
    """Transcreve enviando o arquivo para a API, modelo whisper-1.

    O audio sai da maquina. Para conteudo sensivel, use WhisperLocalBackend.
    """

    def __init__(self, settings: Settings | None = None, client: Any | None = None) -> None:
        """Recebe as configuracoes e, opcionalmente, um cliente ja construido."""
        self.settings = settings or Settings.from_env()
        self._client = client

    def _obter_cliente(self) -> Any:
        """Constroi o cliente da API sob demanda, exigindo a chave do ambiente."""
        if self._client is None:
            from openai import OpenAI

            self._client = OpenAI(api_key=self.settings.require_api_key())
        return self._client

    def transcribe(self, path: Path, language: str | None = None) -> str:
        """Envia o audio para a API e devolve o texto transcrito."""
        idioma = language if language is not None else self.settings.language
        cliente = self._obter_cliente()
        modelo = self.settings.whisper_api_model

        logger.info("Transcrevendo via API (%s): %s", modelo, path.name)
        try:
            with open(path, "rb") as audio:
                parametros: dict[str, Any] = {
                    "model": modelo,
                    "file": audio,
                    "response_format": "text",
                }
                if idioma:
                    parametros["language"] = idioma
                resposta = cliente.audio.transcriptions.create(**parametros)
        except Exception as exc:
            raise TranscriptionError(f"Falha na transcricao pela API: {exc}") from exc

        texto = resposta if isinstance(resposta, str) else getattr(resposta, "text", "")
        texto = (texto or "").strip()
        if not texto:
            raise TranscriptionError("A API devolveu uma transcricao vazia.")

        logger.debug("Transcricao recebida com %d caracteres.", len(texto))
        return texto
