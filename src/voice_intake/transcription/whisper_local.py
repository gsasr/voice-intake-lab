"""Backend de transcricao local, sem enviar audio para fora da maquina."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ..config import Settings
from .base import TranscriptionBackend, TranscriptionError

logger = logging.getLogger(__name__)


class WhisperLocalBackend(TranscriptionBackend):
    """Transcreve com faster-whisper rodando na propria maquina.

    O import de faster_whisper e tardio, para que quem nao instalou o extra
    opcional consiga importar o pacote normalmente. Nao ha chamada de rede na
    transcricao: apenas o primeiro download dos pesos do modelo usa a rede, e
    ele fica em cache local.
    """

    def __init__(
        self,
        model_size: str | None = None,
        settings: Settings | None = None,
        device: str = "cpu",
        compute_type: str = "int8",
    ) -> None:
        """Define o tamanho do modelo e como ele sera executado."""
        self.settings = settings or Settings.from_env()
        self.model_size = model_size or self.settings.whisper_local_model
        self.device = device
        self.compute_type = compute_type
        self._model: Any | None = None

    def _obter_modelo(self) -> Any:
        """Carrega o modelo local sob demanda e o mantem em memoria."""
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise TranscriptionError(
                    "Transcricao local exige a dependencia opcional faster-whisper. "
                    'Instale com: pip install -e ".[local]"'
                ) from exc

            logger.info(
                "Carregando modelo local '%s' (%s, %s).",
                self.model_size,
                self.device,
                self.compute_type,
            )
            self._model = WhisperModel(
                self.model_size, device=self.device, compute_type=self.compute_type
            )
        return self._model

    def transcribe(self, path: Path, language: str | None = None) -> str:
        """Transcreve o audio localmente e devolve o texto concatenado."""
        idioma = language if language is not None else self.settings.language
        modelo = self._obter_modelo()

        logger.info("Transcrevendo localmente: %s", path.name)
        try:
            segmentos, _info = modelo.transcribe(str(path), language=idioma or None)
            texto = " ".join(segmento.text.strip() for segmento in segmentos).strip()
        except Exception as exc:
            raise TranscriptionError(f"Falha na transcricao local: {exc}") from exc

        if not texto:
            raise TranscriptionError("O modelo local devolveu uma transcricao vazia.")

        logger.debug("Transcricao local com %d caracteres.", len(texto))
        return texto
