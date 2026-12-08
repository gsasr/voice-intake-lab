"""Fonte de audio baseada em arquivo ja existente no disco."""

from __future__ import annotations

import logging
from pathlib import Path

from .base import AudioSource, AudioSourceError

logger = logging.getLogger(__name__)

FORMATOS_SUPORTADOS: frozenset[str] = frozenset(
    {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm", ".mp4", ".mpga"}
)


class FileAudioSource(AudioSource):
    """Le um arquivo de audio existente, validando caminho e formato."""

    owns_capture = False

    def __init__(self, path: str | Path) -> None:
        """Guarda o caminho informado, sem tocar no disco ainda."""
        self.path = Path(path)

    def capture(self) -> Path:
        """Valida o arquivo e devolve seu caminho absoluto."""
        if not self.path.exists():
            raise AudioSourceError(f"Arquivo de audio nao encontrado: {self.path}")
        if not self.path.is_file():
            raise AudioSourceError(f"O caminho nao e um arquivo: {self.path}")

        sufixo = self.path.suffix.lower()
        if sufixo not in FORMATOS_SUPORTADOS:
            suportados = ", ".join(sorted(FORMATOS_SUPORTADOS))
            raise AudioSourceError(
                f"Formato de audio nao suportado: '{sufixo or 'sem extensao'}'. "
                f"Formatos aceitos: {suportados}."
            )

        if self.path.stat().st_size == 0:
            raise AudioSourceError(f"Arquivo de audio vazio: {self.path}")

        logger.debug("Audio de entrada validado: %s", self.path)
        return self.path.resolve()
