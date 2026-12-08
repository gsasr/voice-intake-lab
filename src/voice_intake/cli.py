"""Interface de linha de comando do motor de captura por voz."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import typer

from .audio.file_source import FileAudioSource
from .audio.mic_source import MicAudioSource
from .config import Settings
from .extraction import OllamaLLMClient, OpenAILLMClient, StructuredExtractor
from .pipeline import IntakeResult, VoiceIntakePipeline
from .transcription.base import TranscriptionBackend
from .transcription.whisper_api import WhisperAPIBackend
from .transcription.whisper_local import WhisperLocalBackend

app = typer.Typer(
    help="Captura estruturada por voz: audio, transcricao, JSON validado por schema.",
    no_args_is_help=True,
    add_completion=False,
)


def _configurar_log(verbose: bool) -> None:
    """Ajusta o nivel de log conforme a verbosidade pedida."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )


def _diretorio_de_schemas() -> Path:
    """Descobre o diretorio de schemas, preferindo o do diretorio atual."""
    local = Path.cwd() / "schemas"
    if local.is_dir():
        return local
    return Path(__file__).resolve().parents[2] / "schemas"


def _carregar_schema(referencia: str) -> dict[str, Any]:
    """Carrega o schema por caminho de arquivo ou por nome conhecido."""
    candidato = Path(referencia)
    if not candidato.is_file():
        candidato = _diretorio_de_schemas() / f"{referencia}.json"
    if not candidato.is_file():
        raise typer.BadParameter(
            f"Schema nao encontrado: '{referencia}'. Use 'intake schemas' para listar."
        )
    try:
        return json.loads(candidato.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise typer.BadParameter(f"Schema invalido em {candidato}: {exc}") from exc


def _montar_backend(nome: str, settings: Settings) -> TranscriptionBackend:
    """Instancia o backend de transcricao escolhido."""
    if nome == "api":
        return WhisperAPIBackend(settings)
    if nome == "local":
        return WhisperLocalBackend(settings=settings)
    raise typer.BadParameter("Backend deve ser 'api' ou 'local'.")


def _executar(
    source: FileAudioSource | MicAudioSource,
    schema: dict[str, Any],
    backend_nome: str,
    auto_confirm: bool,
    settings: Settings,
    *,
    extraction: str = "ollama",
    allow_network: bool = False,
    speak: bool = False,
) -> IntakeResult:
    """Monta o pipeline e executa a captura."""
    if extraction not in {"ollama", "api"}:
        raise typer.BadParameter("Extrator deve ser 'ollama' ou 'api'.")
    if (backend_nome == "api" or extraction == "api" or speak) and not allow_network:
        raise typer.BadParameter("Envio de áudio ou texto exige --allow-network.")
    backend = _montar_backend(backend_nome, settings)
    client = OpenAILLMClient(settings) if extraction == "api" else OllamaLLMClient(settings, schema=schema)
    extractor = StructuredExtractor(client, settings)
    pipeline = VoiceIntakePipeline(source, backend, extractor, schema, settings)
    return pipeline.run(auto_confirm=auto_confirm, speak=speak)


def _reportar(resultado: IntakeResult) -> None:
    """Imprime um resumo legivel do resultado da captura."""
    typer.echo("")
    typer.echo("Transcricao:")
    typer.echo(resultado.transcript)
    typer.echo("")
    typer.echo("Payload extraido:")
    typer.echo(json.dumps(resultado.payload, indent=2, ensure_ascii=False))
    typer.echo("")
    typer.echo(f"Tentativas de extracao: {resultado.attempts}")
    if resultado.confirmed and resultado.output_path is not None:
        typer.echo(f"Registro salvo em: {resultado.output_path}")
    else:
        typer.echo("Registro nao confirmado, nada foi salvo.")


@app.command("file")
def capturar_arquivo(
    path: Path = typer.Argument(..., help="Arquivo de audio a transcrever."),
    schema: str = typer.Option(..., "--schema", help="Caminho ou nome do JSON Schema."),
    backend: str = typer.Option("local", "--backend", help="Backend de transcrição: local ou api."),
    extraction: str = typer.Option("ollama", "--extractor", help="Backend de extração: ollama ou api."),
    allow_network: bool = typer.Option(False, "--allow-network", help="Autoriza os serviços remotos selecionados."),
    speak: bool = typer.Option(False, "--speak", help="Envia o resumo ao gTTS com --allow-network."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Aprovação em lote se nenhum campo estiver marcado como incerto."),
    keep_audio: bool = typer.Option(
        False, "--keep-audio", help="Compatibilidade. Arquivos de entrada são sempre preservados."
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detalhado."),
) -> None:
    """Captura a partir de um arquivo de audio existente."""
    _configurar_log(verbose)
    settings = Settings.from_env()
    if keep_audio:
        settings.discard_audio = False
    resultado = _executar(
        FileAudioSource(path), _carregar_schema(schema), backend, yes, settings,
        extraction=extraction, allow_network=allow_network, speak=speak,
    )
    _reportar(resultado)


@app.command("mic")
def capturar_microfone(
    schema: str = typer.Option(..., "--schema", help="Caminho ou nome do JSON Schema."),
    backend: str = typer.Option("local", "--backend", help="Backend de transcrição: local ou api."),
    extraction: str = typer.Option("ollama", "--extractor", help="Backend de extração: ollama ou api."),
    allow_network: bool = typer.Option(False, "--allow-network", help="Autoriza os serviços remotos selecionados."),
    speak: bool = typer.Option(False, "--speak", help="Envia o resumo ao gTTS com --allow-network."),
    seconds: int = typer.Option(120, "--seconds", help="Duracao maxima da gravacao."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Aprovação em lote se nenhum campo estiver marcado como incerto."),
    keep_audio: bool = typer.Option(
        False, "--keep-audio", help="Mantem o audio gravado apos a transcricao."
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detalhado."),
) -> None:
    """Captura gravando do microfone, com corte automatico por silencio."""
    _configurar_log(verbose)
    settings = Settings.from_env()
    if keep_audio:
        settings.discard_audio = False
    fonte = MicAudioSource(max_seconds=seconds)
    typer.echo("Fale agora. A gravacao para sozinha apos o silencio.")
    resultado = _executar(
        fonte, _carregar_schema(schema), backend, yes, settings,
        extraction=extraction, allow_network=allow_network, speak=speak,
    )
    _reportar(resultado)


@app.command("schemas")
def listar_schemas() -> None:
    """Lista os schemas disponiveis no diretorio de schemas."""
    diretorio = _diretorio_de_schemas()
    if not diretorio.is_dir():
        typer.echo(f"Diretorio de schemas nao encontrado: {diretorio}")
        raise typer.Exit(code=1)

    arquivos = sorted(diretorio.glob("*.json"))
    if not arquivos:
        typer.echo(f"Nenhum schema em {diretorio}")
        return

    typer.echo(f"Schemas em {diretorio}:")
    for arquivo in arquivos:
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            titulo = dados.get("title", "sem titulo")
        except json.JSONDecodeError:
            titulo = "JSON invalido"
        typer.echo(f"  {arquivo.stem:<24} {titulo}")


if __name__ == "__main__":  # pragma: no cover
    app()
