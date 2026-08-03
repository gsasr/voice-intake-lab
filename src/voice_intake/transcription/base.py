"""Contrato de backend de transcricao."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class TranscriptionError(RuntimeError):
    """Erro durante a transcricao do audio."""


class TranscriptionBackend(ABC):
    """Backend que converte um arquivo de audio em texto."""

    @abstractmethod
    def transcribe(self, path: Path, language: str | None = None) -> str:
        """Transcreve o audio do caminho informado e devolve o texto puro."""
        raise NotImplementedError
