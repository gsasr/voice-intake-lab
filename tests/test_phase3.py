"""Regression checks for safe local capture and persistence."""
import json
from types import SimpleNamespace
from pathlib import Path

import pytest
from jsonschema import ValidationError
from typer import BadParameter

from voice_intake.audio.file_source import FileAudioSource
from voice_intake.cli import _executar
from voice_intake.config import Settings
from voice_intake.extraction import OllamaLLMClient, StructuredExtractor
from voice_intake.extraction.extractor import validate_payload
from voice_intake.pipeline import VoiceIntakePipeline

from conftest import FakeLLMClient
from test_pipeline import FakeBackend


def test_file_never_deleted_and_uncertain_batch_not_written(tmp_path, schema, payload_valido):
    audio = tmp_path / "provided.wav"
    audio.write_bytes(b"synthetic fixture")
    output = tmp_path / "outputs"
    settings = Settings(out_dir=output, discard_audio=True)
    draft = {**payload_valido, "campos_incertos": ["pendencias"]}
    pipeline = VoiceIntakePipeline(
        FileAudioSource(audio), FakeBackend("Texto fictício."),
        StructuredExtractor(FakeLLMClient([json.dumps(draft)]), settings),
        schema, settings,
    )
    result = pipeline.run(auto_confirm=True)
    assert audio.read_bytes() == b"synthetic fixture"
    assert not result.confirmed
    assert result.output_path is None
    assert not output.exists()


def test_empty_or_false_calendar_date_is_invalid():
    schema = json.loads((Path(__file__).resolve().parents[1] / "schemas/registro_acao.json").read_text(encoding="utf-8"))
    for date in ("0000-01-01", "2026-02-29", ""):
        with pytest.raises(ValidationError):
            validate_payload({
                "tipo": "reuniao_rh", "acao": "Revisar", "responsavel": "Equipe", "prazo": date,
            }, schema)


def test_cli_requires_network_permission_before_capture():
    with pytest.raises(BadParameter, match="--allow-network"):
        _executar(FileAudioSource("inexistente.wav"), {"type": "object"}, "api", False, Settings())


def test_ollama_requests_the_schema_in_loopback(monkeypatch):
    schema = {"type": "object", "properties": {"acao": {"type": "string", "pattern": r"\S"}}}
    requests = []
    response = SimpleNamespace(status=200, read=lambda: b'{"message":{"content":"{}"}}')
    connection = SimpleNamespace(
        request=lambda *args: requests.append(args), getresponse=lambda: response, close=lambda: None,
    )

    def connect(host, port, timeout):
        assert (host, port) == ("127.0.0.1", 11434)
        return connection

    monkeypatch.setattr("voice_intake.extraction.ollama_client.http.client.HTTPConnection", connect)
    assert OllamaLLMClient(Settings(), schema=schema).complete("Relato fictício") == "{}"
    assert json.loads(requests[0][2])["format"]["properties"] == {
        "acao": {"type": "string", "minLength": 1}
    }
    assert schema["properties"]["acao"]["pattern"] == r"\S"


def test_ollama_falls_back_to_json_if_grammar_is_rejected(monkeypatch):
    client = OllamaLLMClient(Settings(), schema={"type": "object"})
    calls = []

    def chat(prompt, output_format):
        calls.append(output_format)
        if isinstance(output_format, dict):
            return 400, None
        return 200, {"message": {"content": "{}"}}

    monkeypatch.setattr(client, "_chat", chat)
    assert client.complete("Relato fictício") == "{}"
    assert client.complete("Novo relato fictício") == "{}"
    assert calls == [{"type": "object"}, "json", "json"]
