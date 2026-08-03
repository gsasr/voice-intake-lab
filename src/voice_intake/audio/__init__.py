"""Fontes de audio do pipeline."""

from .base import AudioSource, AudioSourceError
from .file_source import FileAudioSource
from .mic_source import MicAudioSource

__all__ = ["AudioSource", "AudioSourceError", "FileAudioSource", "MicAudioSource"]
