"""Teste de ponta a ponta do pipeline com fonte e backend dublados."""

from __future__ import annotations

import json
import wave
from pathlib import Path
from typing import Any

from conftest import FakeLLMClient

from voice_intake.audio.base import AudioSource
from voice_intake.config import Settings
from voice_intake.extraction.extractor import StructuredExtractor
from voice_intake.pipeline import VoiceIntakePipeline
from voice_intake.transcription.base import TranscriptionBackend

TRANSCRICAO = "Alinhamento rapido com Ana e Bruno, nada pendente."


class FakeAudioSource(AudioSource):
    """Fonte que cria um wav minimo em disco para o pipeline consumir."""

    def __init__(self, destino: Path) -> None:
        self.destino = destino

    def capture(self) -> Path:
        with wave.open(str(self.destino), "wb") as arquivo:
            arquivo.setnchannels(1)
            arquivo.setsampwidth(2)
            arquivo.setframerate(16_000)
            arquivo.writeframes(b"\x00\x00" * 1600)
        return self.destino


class FakeBackend(TranscriptionBackend):
    """Backend que devolve uma transcricao fixa e registra a chamada."""

    def __init__(self, texto: str) -> None:
        self.texto = texto
        self.chamadas: list[Path] = []

    def transcribe(self, path: Path, language: str | None = None) -> str:
        self.chamadas.append(path)
        assert path.exists(), "o audio precisa existir no momento da transcricao"
        return self.texto


def _payload(payload_valido: dict[str, Any]) -> dict[str, Any]:
    """Ajusta o payload de referencia para o cenario deste teste."""
    dados = dict(payload_valido)
    dados["tipo_registro"] = "alinhamento_rapido"
    dados["pendencias"] = []
    dados["campos_incertos"] = []
    return dados


def test_pipeline_auto_confirm_persiste_e_descarta_audio(
    tmp_path: Path, schema: dict[str, Any], payload_valido: dict[str, Any]
) -> None:
    """Com auto_confirm, o registro e salvo e o audio de entrada e apagado."""
    esperado = _payload(payload_valido)
    audio = tmp_path / "entrada.wav"
    fonte = FakeAudioSource(audio)
    backend = FakeBackend(TRANSCRICAO)
    cliente = FakeLLMClient([json.dumps(esperado, ensure_ascii=False)])
    settings = Settings(
        openai_api_key="chave-de-teste",
        out_dir=tmp_path / "out",
        discard_audio=True,
    )
    extrator = StructuredExtractor(cliente, settings)

    pipeline = VoiceIntakePipeline(fonte, backend, extrator, schema, settings)
    resultado = pipeline.run(auto_confirm=True)

    assert resultado.transcript == TRANSCRICAO
    assert resultado.payload == esperado
    assert resultado.confirmed is True
    assert resultado.attempts == 1
    assert resultado.audio_path == audio

    assert backend.chamadas == [audio]
    assert not audio.exists(), "o audio de entrada deve ser descartado apos a transcricao"

    assert resultado.output_path is not None
    salvo = json.loads(resultado.output_path.read_text(encoding="utf-8"))
    assert salvo["payload"] == esperado
    assert salvo["transcript"] == TRANSCRICAO
    # Sem confirmacao falada no modo automatico, nenhum mp3 e gerado.
    assert resultado.confirmation_audio is None


def test_pipeline_respeita_keep_audio(
    tmp_path: Path, schema: dict[str, Any], payload_valido: dict[str, Any]
) -> None:
    """Com discard_audio desligado, o arquivo de entrada permanece no disco."""
    esperado = _payload(payload_valido)
    audio = tmp_path / "entrada.wav"
    settings = Settings(
        openai_api_key="chave-de-teste",
        out_dir=tmp_path / "out",
        discard_audio=False,
    )
    extrator = StructuredExtractor(
        FakeLLMClient([json.dumps(esperado, ensure_ascii=False)]), settings
    )

    pipeline = VoiceIntakePipeline(
        FakeAudioSource(audio), FakeBackend(TRANSCRICAO), extrator, schema, settings
    )
    pipeline.run(auto_confirm=True)

    assert audio.exists()
