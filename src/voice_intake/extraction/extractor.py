"""Extracao de dados estruturados validada contra um JSON Schema."""

from __future__ import annotations

import json
import logging
from typing import Any, Protocol, runtime_checkable

from jsonschema import FormatChecker, ValidationError, validate
from referencing import Registry

from ..config import Settings
from .prompts import INSTRUCAO_SISTEMA, build_extraction_prompt, build_retry_suffix

logger = logging.getLogger(__name__)


def validate_payload(payload: dict[str, Any], schema: dict[str, Any]) -> None:
    """Valida o contrato e formatos locais sem resolução remota de referências."""
    validate(instance=payload, schema=schema, format_checker=FormatChecker(), registry=Registry())


class ExtractionError(RuntimeError):
    """A extracao falhou em produzir um objeto valido dentro do limite de tentativas."""


@runtime_checkable
class LLMClient(Protocol):
    """Contrato minimo de um cliente de modelo de linguagem."""

    def complete(self, prompt: str) -> str:
        """Recebe um prompt e devolve a resposta em texto puro."""
        ...


class OpenAILLMClient:
    """Cliente de extracao usando a API da OpenAI."""

    def __init__(self, settings: Settings | None = None, client: Any | None = None) -> None:
        """Recebe as configuracoes e, opcionalmente, um cliente ja construido."""
        self.settings = settings or Settings.from_env()
        self._client = client
        # Modelos de raciocinio recusam temperature diferente do padrao. A
        # primeira recusa desliga o parametro para as chamadas seguintes.
        self._aceita_temperatura = True

    def _obter_cliente(self) -> Any:
        """Constroi o cliente sob demanda, exigindo a chave do ambiente."""
        if self._client is None:
            from openai import OpenAI

            self._client = OpenAI(api_key=self.settings.require_api_key())
        return self._client

    def complete(self, prompt: str) -> str:
        """Envia o prompt ao modelo e devolve o texto da resposta."""
        from openai import BadRequestError

        cliente = self._obter_cliente()
        mensagens = [
            {"role": "system", "content": INSTRUCAO_SISTEMA},
            {"role": "user", "content": prompt},
        ]

        if self._aceita_temperatura:
            try:
                resposta = cliente.chat.completions.create(
                    model=self.settings.extraction_model,
                    temperature=0,
                    messages=mensagens,
                )
                return resposta.choices[0].message.content or ""
            except BadRequestError as exc:
                if "temperature" not in str(exc):
                    raise
                logger.debug(
                    "modelo %s nao aceita temperature, seguindo sem o parametro.",
                    self.settings.extraction_model,
                )
                self._aceita_temperatura = False

        resposta = cliente.chat.completions.create(
            model=self.settings.extraction_model, messages=mensagens
        )
        return resposta.choices[0].message.content or ""


class StructuredExtractor:
    """Converte transcricao em objeto JSON validado contra um schema.

    O schema e um parametro, nao uma constante do modulo: o extrator e agnostico
    de dominio. Cada saida do modelo passa por jsonschema.validate e, quando
    invalida, a mensagem de erro volta para o modelo em uma nova tentativa.
    """

    def __init__(self, client: LLMClient, settings: Settings | None = None) -> None:
        """Recebe o cliente de modelo e as configuracoes de execucao."""
        self.client = client
        self.settings = settings or Settings.from_env()
        self.last_attempts: int = 0

    def extract(self, transcript: str, schema: dict[str, Any]) -> dict[str, Any]:
        """Extrai e valida o objeto estruturado a partir da transcricao.

        Levanta ExtractionError se o limite de tentativas for atingido sem uma
        saida valida. O numero de tentativas gastas fica em `last_attempts`.
        """
        if not transcript or not transcript.strip():
            raise ExtractionError("Transcricao vazia, nada a extrair.")

        max_tentativas = max(1, self.settings.max_extraction_attempts)
        prompt = build_extraction_prompt(transcript, schema)
        ultimo_erro = ""
        self.last_attempts = 0

        for tentativa in range(1, max_tentativas + 1):
            self.last_attempts = tentativa
            bruto = self.client.complete(prompt)
            logger.debug(
                "extracao tentativa=%d/%d caracteres_resposta=%d",
                tentativa,
                max_tentativas,
                len(bruto or ""),
            )

            try:
                payload = self._interpretar(bruto)
                validate_payload(payload, schema)
            except (ValidationError, ValueError) as exc:
                ultimo_erro = self._mensagem_de_erro(exc)
                logger.debug(
                    "extracao tentativa=%d resultado=invalido erro=%s",
                    tentativa,
                    ultimo_erro.replace("\n", " ")[:300],
                )
                prompt = build_extraction_prompt(transcript, schema) + build_retry_suffix(
                    bruto or "", ultimo_erro
                )
                continue

            logger.debug("extracao tentativa=%d resultado=valido", tentativa)
            return payload

        raise ExtractionError(
            f"Nao foi possivel obter um objeto valido em {max_tentativas} tentativas. "
            f"Ultimo erro: {ultimo_erro}"
        )

    @staticmethod
    def _mensagem_de_erro(exc: Exception) -> str:
        """Formata o erro de validacao de forma util para o modelo corrigir."""
        if isinstance(exc, ValidationError):
            caminho = "/".join(str(parte) for parte in exc.absolute_path) or "(raiz)"
            return f"Campo '{caminho}': {exc.message}"
        return str(exc)

    @staticmethod
    def _interpretar(bruto: str) -> dict[str, Any]:
        """Limpa cercas de codigo e converte a resposta em dicionario."""
        texto = (bruto or "").strip()
        if not texto:
            raise ValueError("O modelo devolveu uma resposta vazia.")

        if texto.startswith("```"):
            linhas = texto.splitlines()
            linhas = linhas[1:]
            if linhas and linhas[-1].strip().startswith("```"):
                linhas = linhas[:-1]
            texto = "\n".join(linhas).strip()

        if not texto.startswith("{"):
            texto = StructuredExtractor._recortar_objeto(texto)

        try:
            payload = json.loads(texto)
        except json.JSONDecodeError as exc:
            raise ValueError(f"A resposta nao e JSON valido: {exc}") from exc

        if not isinstance(payload, dict):
            raise ValueError("A resposta deve ser um objeto JSON, nao uma lista ou escalar.")
        json.dumps(payload, allow_nan=False)
        return payload

    @staticmethod
    def _recortar_objeto(texto: str) -> str:
        """Recorta o primeiro objeto JSON balanceado presente no texto."""
        inicio = texto.find("{")
        if inicio == -1:
            raise ValueError("Nenhum objeto JSON encontrado na resposta.")

        profundidade = 0
        dentro_de_string = False
        escapado = False
        for posicao in range(inicio, len(texto)):
            caractere = texto[posicao]
            if dentro_de_string:
                if escapado:
                    escapado = False
                elif caractere == "\\":
                    escapado = True
                elif caractere == '"':
                    dentro_de_string = False
                continue
            if caractere == '"':
                dentro_de_string = True
            elif caractere == "{":
                profundidade += 1
            elif caractere == "}":
                profundidade -= 1
                if profundidade == 0:
                    return texto[inicio : posicao + 1]

        raise ValueError("Objeto JSON incompleto na resposta.")
