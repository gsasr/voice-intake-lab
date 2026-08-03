"""Motor de captura estruturada por voz, agnostico de dominio."""

from .config import Settings
from .pipeline import IntakeResult, VoiceIntakePipeline

__version__ = "0.1.0"

__all__ = ["IntakeResult", "Settings", "VoiceIntakePipeline", "__version__"]
