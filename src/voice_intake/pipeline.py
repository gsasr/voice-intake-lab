"""Orquestracao do fluxo de captura estruturada por voz."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from .audio.base import AudioSource
from .config import Settings
from .extraction.extractor import StructuredExtractor, validate_payload
from .speech.tts import SpeechError, confirm_aloud, summarize_payload
from .transcription.base import TranscriptionBackend

logger = logging.getLogger(__name__)

RESPOSTAS_SIM = {"s", "sim", "y", "yes"}
RESPOSTAS_NAO = {"n", "nao", "não", "no"}


@dataclass
class IntakeResult:
    """Resultado de uma execucao do pipeline."""

    transcript: str
    payload: dict[str, Any]
    audio_path: Path
    confirmed: bool
    attempts: int
    output_path: Path | None = None
    confirmation_audio: Path | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class VoiceIntakePipeline:
    """Encadeia captura, transcricao, extracao validada e confirmacao.

    O schema e injetado na construcao: o pipeline nao conhece o dominio do dado
    que esta capturando.
    """

    def __init__(
        self,
        source: AudioSource,
        backend: TranscriptionBackend,
        extractor: StructuredExtractor,
        schema: dict[str, Any],
        settings: Settings | None = None,
    ) -> None:
        """Recebe as quatro pecas do fluxo e as configuracoes de execucao."""
        self.source = source
        self.backend = backend
        self.extractor = extractor
        self.schema = schema
        self.settings = settings or extractor.settings or Settings.from_env()

    def run(self, auto_confirm: bool = False, *, speak: bool = False) -> IntakeResult:
        """Executa o fluxo completo e devolve o resultado da captura.

        auto_confirm habilita lotes sem campos incertos. No modo interativo,
        o resumo é exibido no terminal e o registro só é salvo após confirmação.
        speak=True também gera um resumo de áudio via gTTS.
        """
        audio_path = self.source.capture()

        try:
            transcript = self.backend.transcribe(audio_path, self.settings.language)
        finally:
            if self.source.owns_capture:
                self._descartar_audio(audio_path)
        logger.info("Transcricao concluida (%d caracteres).", len(transcript))

        payload = self.extractor.extract(transcript, self.schema)
        tentativas = self.extractor.last_attempts
        logger.info("Extracao validada em %d tentativa(s).", tentativas)

        resultado = IntakeResult(
            transcript=transcript,
            payload=payload,
            audio_path=audio_path,
            confirmed=False,
            attempts=tentativas,
            metadata={
                "gerado_em": datetime.now().isoformat(timespec="seconds"),
                "schema_title": self.schema.get("title"),
                "auto_confirm": auto_confirm,
            },
        )

        if auto_confirm:
            resultado.confirmed = not bool(payload.get("campos_incertos"))
        else:
            print(summarize_payload(payload, self.schema))
            if speak:
                try:
                    resultado.confirmation_audio = confirm_aloud(payload, self.schema, self.settings)
                    self._tocar(resultado.confirmation_audio)
                except SpeechError:
                    logger.warning("Áudio de confirmação indisponível. Use a revisão em texto.")
            resultado.confirmed = self._perguntar()

        if resultado.confirmed:
            resultado.output_path = self._persistir(resultado)
        else:
            logger.info("Registro descartado pela pessoa, nada foi persistido.")

        return resultado

    def _descartar_audio(self, audio_path: Path) -> None:
        """Apaga o audio de entrada apos a transcricao, se configurado."""
        if not self.settings.discard_audio:
            logger.debug("Descarte de audio desativado, mantendo %s", audio_path)
            return
        try:
            Path(audio_path).unlink(missing_ok=True)
            logger.info("Audio de entrada descartado apos a transcricao: %s", audio_path)
        except OSError as exc:
            logger.warning("Nao foi possivel descartar o audio %s: %s", audio_path, exc)

    def _persistir(self, resultado: IntakeResult) -> Path:
        """Grava o registro confirmado em out/ e devolve o caminho do arquivo."""
        if not resultado.confirmed:
            raise ValueError("O registro precisa ser confirmado antes da persistência.")
        validate_payload(resultado.payload, self.schema)
        destino = (
            self.settings.ensure_out_dir() / f"intake_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex}.json"
        )
        conteudo = {
            "payload": resultado.payload,
            "transcript": resultado.transcript,
            "attempts": resultado.attempts,
            "metadata": resultado.metadata,
        }
        serializado = json.dumps(conteudo, indent=2, ensure_ascii=False, allow_nan=False)
        arquivo = tempfile.NamedTemporaryFile(
            mode="w", dir=destino.parent, prefix=".intake-", suffix=".tmp",
            encoding="utf-8", delete=False
        )
        temporario = Path(arquivo.name)
        try:
            with arquivo:
                arquivo.write(serializado)
            temporario.replace(destino)
        finally:
            temporario.unlink(missing_ok=True)
        logger.info("Registro persistido em %s", destino)
        return destino

    @staticmethod
    def _perguntar() -> bool:
        """Pergunta no terminal se o registro deve ser gravado."""
        while True:
            try:
                resposta = input("Confirma o registro? [s/n]: ").strip().lower()
            except EOFError:
                return False
            if resposta in RESPOSTAS_SIM:
                return True
            if resposta in RESPOSTAS_NAO:
                return False
            print("Responda com 's' para confirmar ou 'n' para descartar.")

    @staticmethod
    def _tocar(caminho: Path) -> None:
        """Reproduz o mp3 de confirmacao, sem interromper o fluxo em caso de falha."""
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(caminho))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.run(["afplay", str(caminho)], check=False)
            else:
                subprocess.run(["xdg-open", str(caminho)], check=False)
        except Exception as exc:  # pragma: no cover - depende do ambiente
            logger.warning("Nao foi possivel reproduzir o audio: %s", exc)
            print(f"Audio de confirmacao disponivel em: {caminho}")
