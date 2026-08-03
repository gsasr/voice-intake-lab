"""Confirmacao falada do que foi extraido."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from ..config import Settings

logger = logging.getLogger(__name__)

CAMPO_INCERTEZA = "campos_incertos"
CAMPO_CONFIANCA = "confianca"


class SpeechError(RuntimeError):
    """Falha ao gerar o audio de confirmacao."""


def _rotulo(nome: str, definicao: dict[str, Any]) -> str:
    """Devolve o rotulo legivel de um campo, preferindo o title do schema."""
    titulo = definicao.get("title")
    if isinstance(titulo, str) and titulo.strip():
        return titulo.strip()
    return nome.replace("_", " ")


def _juntar(itens: list[str]) -> str:
    """Junta itens em uma enumeracao falada natural."""
    limpos = [item for item in itens if item]
    if not limpos:
        return ""
    if len(limpos) == 1:
        return limpos[0]
    return f"{', '.join(limpos[:-1])} e {limpos[-1]}"


def _formatar_valor(valor: Any) -> str:
    """Converte um valor arbitrario do payload em texto falavel."""
    if valor is None:
        return "nao informado"
    if isinstance(valor, bool):
        return "sim" if valor else "nao"
    if isinstance(valor, (int, float)):
        return str(valor)
    if isinstance(valor, str):
        return valor.replace("_", " ").strip()
    if isinstance(valor, list):
        return _juntar([_formatar_valor(item) for item in valor])
    if isinstance(valor, dict):
        # O primeiro campo textual carrega o conteudo principal do item, entao
        # ele e falado sem rotulo. Os demais recebem o nome do campo na frente.
        partes: list[str] = []
        for indice, (chave, item) in enumerate(
            (chave, item) for chave, item in valor.items() if item is not None
        ):
            texto = _formatar_valor(item)
            if indice == 0 and isinstance(item, str):
                partes.append(texto)
            else:
                partes.append(f"{chave.replace('_', ' ')} {texto}")
        return ", ".join(partes)
    return str(valor)


def summarize_payload(payload: dict[str, Any], schema: dict[str, Any]) -> str:
    """Monta um resumo em linguagem natural do payload extraido.

    O resumo e generico: percorre as propriedades declaradas no schema e usa os
    respectivos titles como rotulos. Os itens de `campos_incertos` sao sempre
    enunciados de forma explicita, para que a pessoa possa corrigir antes de
    confirmar.
    """
    propriedades: dict[str, Any] = schema.get("properties", {}) or {}
    frases: list[str] = ["Confirmando o registro."]

    ordem = [chave for chave in propriedades if chave in payload]
    ordem += [chave for chave in payload if chave not in propriedades]

    for chave in ordem:
        if chave in (CAMPO_INCERTEZA, CAMPO_CONFIANCA):
            continue
        valor = payload.get(chave)
        if valor is None or (isinstance(valor, (list, dict, str)) and len(valor) == 0):
            continue
        definicao = propriedades.get(chave, {}) or {}
        texto = _formatar_valor(valor).rstrip(" .;,")
        frases.append(f"{_rotulo(chave, definicao)}: {texto}.")

    incertos = payload.get(CAMPO_INCERTEZA) or []
    if isinstance(incertos, list) and incertos:
        legiveis = [
            _rotulo(str(campo), propriedades.get(str(campo), {}) or {}) for campo in incertos
        ]
        frases.append(f"Atencao, os seguintes campos ficaram incertos: {_juntar(legiveis)}.")
    else:
        frases.append("Nenhum campo ficou marcado como incerto.")

    confianca = payload.get(CAMPO_CONFIANCA)
    if isinstance(confianca, (int, float)):
        frases.append(f"Confianca da extracao: {round(float(confianca) * 100)} por cento.")

    frases.append("Confirma o registro?")
    return " ".join(frases)


def confirm_aloud(
    payload: dict[str, Any],
    schema: dict[str, Any],
    settings: Settings | None = None,
) -> Path:
    """Gera o mp3 de confirmacao falada do payload e devolve o caminho."""
    try:
        from gtts import gTTS
    except ImportError as exc:  # pragma: no cover - dependencia base
        raise SpeechError("gTTS nao esta instalado. Instale as dependencias base.") from exc

    config = settings or Settings.from_env()
    texto = summarize_payload(payload, schema)
    destino = config.ensure_out_dir() / f"confirmacao_{datetime.now():%Y%m%d_%H%M%S}.mp3"

    try:
        try:
            voz = gTTS(text=texto, lang=config.tts_lang)
        except ValueError:
            # Algumas versoes do gTTS nao aceitam o codigo regional direto.
            # A variante brasileira e obtida por lang "pt" com tld "com.br".
            logger.debug("gTTS rejeitou lang=%s, usando pt com tld com.br.", config.tts_lang)
            voz = gTTS(text=texto, lang="pt", tld="com.br")
        voz.save(str(destino))
    except SpeechError:
        raise
    except Exception as exc:
        raise SpeechError(f"Falha ao gerar o audio de confirmacao: {exc}") from exc

    logger.info("Confirmacao falada gerada em %s", destino)
    return destino
