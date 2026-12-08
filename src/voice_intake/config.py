"""Configuracao do motor, lida exclusivamente de variaveis de ambiente."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:  # pragma: no cover - dependencia opcional em tempo de teste
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


def _env_bool(nome: str, padrao: bool) -> bool:
    """Le uma variavel de ambiente booleana aceitando true/1/sim/yes."""
    bruto = os.getenv(nome)
    if bruto is None or bruto.strip() == "":
        return padrao
    return bruto.strip().lower() in {"1", "true", "sim", "yes", "y", "on"}


def _env_int(nome: str, padrao: int) -> int:
    """Le uma variavel de ambiente inteira, caindo no padrao se invalida."""
    bruto = os.getenv(nome)
    if bruto is None or bruto.strip() == "":
        return padrao
    try:
        return int(bruto)
    except ValueError:
        return padrao


def _env_str(nome: str, padrao: str) -> str:
    """Le uma variavel de ambiente de texto, tratando vazio como ausente."""
    bruto = os.getenv(nome)
    if bruto is None or bruto.strip() == "":
        return padrao
    return bruto.strip()


@dataclass
class Settings:
    """Parametros de execucao do motor de captura.

    A chave de API nunca vem de argumento de linha de comando nem de arquivo
    versionado. Ela e lida apenas do ambiente (diretamente ou via .env local).
    """

    openai_api_key: str | None = None
    extraction_model: str = "gpt-5.5"
    whisper_api_model: str = "gpt-transcribe"
    whisper_local_model: str = "base"
    language: str | None = "pt"
    tts_lang: str = "pt-br"
    out_dir: Path = field(default_factory=lambda: Path("out"))
    discard_audio: bool = True
    max_extraction_attempts: int = 3
    ollama_model: str = "qwen2.5:0.5b"
    ollama_port: int = 11434

    @classmethod
    def from_env(cls) -> "Settings":
        """Constroi as configuracoes a partir do ambiente."""
        idioma = _env_str("VOICE_INTAKE_LANGUAGE", "pt")
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            extraction_model=_env_str("VOICE_INTAKE_EXTRACTION_MODEL", "gpt-5.5"),
            whisper_api_model=_env_str("VOICE_INTAKE_WHISPER_API_MODEL", "gpt-transcribe"),
            whisper_local_model=_env_str("VOICE_INTAKE_WHISPER_LOCAL_MODEL", "base"),
            language=idioma or None,
            tts_lang=_env_str("VOICE_INTAKE_TTS_LANG", "pt-br"),
            out_dir=Path(_env_str("VOICE_INTAKE_OUT_DIR", "out")),
            discard_audio=_env_bool("VOICE_INTAKE_DISCARD_AUDIO", True),
            max_extraction_attempts=_env_int("VOICE_INTAKE_MAX_ATTEMPTS", 3),
            ollama_model=_env_str("VOICE_INTAKE_OLLAMA_MODEL", "qwen2.5:0.5b"),
            ollama_port=_env_int("VOICE_INTAKE_OLLAMA_PORT", 11434),
        )

    def ensure_out_dir(self) -> Path:
        """Garante que o diretorio de saida existe e devolve o caminho."""
        self.out_dir.mkdir(parents=True, exist_ok=True)
        return self.out_dir

    def require_api_key(self) -> str:
        """Devolve a chave de API ou levanta erro com instrucao explicita."""
        if not self.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY nao encontrada no ambiente. "
                "Defina a variavel ou copie .env.example para .env e preencha."
            )
        return self.openai_api_key
