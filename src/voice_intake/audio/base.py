"""Contrato de fonte de audio."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class AudioSourceError(RuntimeError):
    """Erro ao obter audio de uma fonte."""


class AudioSource(ABC):
    """Fonte de audio do pipeline.

    Uma implementacao entrega um arquivo de audio pronto para transcricao,
    seja lendo do disco, seja gravando do microfone.
    """

    owns_capture = True

    @abstractmethod
    def capture(self) -> Path:
        """Obtem o audio e devolve o caminho do arquivo resultante."""
        raise NotImplementedError
