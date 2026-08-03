"""Testes da extracao estruturada, com o modelo de linguagem dublado."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from conftest import FakeLLMClient
from openai import BadRequestError

from voice_intake.config import Settings
from voice_intake.extraction.extractor import (
    ExtractionError,
    OpenAILLMClient,
    StructuredExtractor,
)

TRANSCRICAO = (
    "Reuniao de equipe de tres de agosto. Estavam a Ana e o Bruno. "
    "Ficou decidido adiar a revisao do roteiro. A Ana levanta os numeros do trimestre."
)


def _settings() -> Settings:
    """Configuracao isolada do ambiente, com o limite padrao de tentativas."""
    return Settings(openai_api_key="chave-de-teste", max_extraction_attempts=3)


def _com_cerca(payload: dict[str, Any]) -> str:
    """Embrulha o payload em uma cerca markdown, como modelos costumam fazer."""
    return "```json\n" + json.dumps(payload, ensure_ascii=False) + "\n```"


def test_limpa_cerca_markdown(schema: dict[str, Any], payload_valido: dict[str, Any]) -> None:
    """JSON dentro de cerca de codigo e limpo e validado na primeira tentativa."""
    cliente = FakeLLMClient([_com_cerca(payload_valido)])
    extrator = StructuredExtractor(cliente, _settings())

    resultado = extrator.extract(TRANSCRICAO, schema)

    assert resultado == payload_valido
    assert extrator.last_attempts == 1


def test_sucede_na_terceira_tentativa(
    schema: dict[str, Any], payload_valido: dict[str, Any]
) -> None:
    """Duas saidas invalidas sao corrigidas e a terceira e aceita."""
    sem_obrigatorio = dict(payload_valido)
    del sem_obrigatorio["confianca"]
    com_extra = dict(payload_valido)
    com_extra["campo_inventado"] = "x"

    cliente = FakeLLMClient(
        [
            json.dumps(sem_obrigatorio, ensure_ascii=False),
            json.dumps(com_extra, ensure_ascii=False),
            json.dumps(payload_valido, ensure_ascii=False),
        ]
    )
    extrator = StructuredExtractor(cliente, _settings())

    resultado = extrator.extract(TRANSCRICAO, schema)

    assert resultado == payload_valido
    assert extrator.last_attempts == 3
    # A retentativa precisa carregar o erro de volta para o modelo.
    assert "Erro de validacao" in cliente.prompts[1]
    assert "Erro de validacao" in cliente.prompts[2]


def test_falha_apos_o_limite(schema: dict[str, Any], payload_valido: dict[str, Any]) -> None:
    """Tres saidas invalidas esgotam o limite e levantam ExtractionError."""
    invalido = dict(payload_valido)
    del invalido["participantes"]
    bruto = json.dumps(invalido, ensure_ascii=False)

    cliente = FakeLLMClient([bruto, bruto, bruto])
    extrator = StructuredExtractor(cliente, _settings())

    with pytest.raises(ExtractionError):
        extrator.extract(TRANSCRICAO, schema)

    assert extrator.last_attempts == 3
    assert cliente.respostas == []


def test_resposta_sem_json_e_tratada_como_invalida(
    schema: dict[str, Any], payload_valido: dict[str, Any]
) -> None:
    """Preambulo em texto puro nao derruba o extrator: ele recorta o objeto."""
    cliente = FakeLLMClient(
        ["Claro, segue o resultado: " + json.dumps(payload_valido, ensure_ascii=False)]
    )
    extrator = StructuredExtractor(cliente, _settings())

    assert extrator.extract(TRANSCRICAO, schema) == payload_valido


def _erro_de_requisicao(mensagem: str) -> BadRequestError:
    """Forja um 400 da API com a mensagem informada, sem tocar na rede."""
    requisicao = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    resposta = httpx.Response(400, request=requisicao)
    return BadRequestError(mensagem, response=resposta, body=None)


class FakeOpenAI:
    """Dubla o cliente da OpenAI, recusando chamadas que enviem temperature."""

    def __init__(self, mensagem_de_erro: str, conteudo: str = "{}") -> None:
        self.mensagem_de_erro = mensagem_de_erro
        self.conteudo = conteudo
        self.chamadas: list[dict[str, Any]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> Any:
        self.chamadas.append(kwargs)
        if "temperature" in kwargs:
            raise _erro_de_requisicao(self.mensagem_de_erro)
        mensagem = SimpleNamespace(content=self.conteudo)
        return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])


def test_modelo_que_recusa_temperature_e_repetido_sem_o_parametro() -> None:
    """Um 400 sobre temperature vira uma nova chamada sem o parametro."""
    fake = FakeOpenAI(
        "Unsupported value: 'temperature' does not support 0 with this model.",
        conteudo='{"ok": true}',
    )
    cliente = OpenAILLMClient(_settings(), client=fake)

    assert cliente.complete("prompt") == '{"ok": true}'
    assert len(fake.chamadas) == 2
    assert "temperature" in fake.chamadas[0]
    assert "temperature" not in fake.chamadas[1]


def test_recusa_de_temperature_e_lembrada_nas_chamadas_seguintes() -> None:
    """A segunda chamada ja sai sem temperature, sem gastar um 400 por tentativa."""
    fake = FakeOpenAI("temperature is not supported with this model.")
    cliente = OpenAILLMClient(_settings(), client=fake)

    cliente.complete("primeiro")
    cliente.complete("segundo")

    # Duas chamadas na primeira vez (400 e retentativa), uma so na segunda.
    assert len(fake.chamadas) == 3
    assert "temperature" not in fake.chamadas[2]


def test_erro_400_de_outra_natureza_nao_e_silenciado() -> None:
    """Um 400 que nao fala de temperature sobe, em vez de virar retentativa."""
    fake = FakeOpenAI("Invalid model id: 'modelo-inexistente'.")
    cliente = OpenAILLMClient(_settings(), client=fake)

    with pytest.raises(BadRequestError):
        cliente.complete("prompt")

    assert len(fake.chamadas) == 1
