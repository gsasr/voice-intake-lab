"""Backends de transcricao."""

from .base import TranscriptionBackend, TranscriptionError
from .whisper_api import WhisperAPIBackend
from .whisper_local import WhisperLocalBackend

__all__ = [
    "TranscriptionBackend",
    "TranscriptionError",
    "WhisperAPIBackend",
    "WhisperLocalBackend",
]
