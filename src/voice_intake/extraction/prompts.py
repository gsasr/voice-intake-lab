"""Montagem dos prompts de extracao estruturada."""

from __future__ import annotations

import json
from typing import Any

INSTRUCAO_SISTEMA = (
    "Voce e um extrator de dados estruturados. Recebe a transcricao de um audio "
    "e um JSON Schema, e devolve um unico objeto JSON valido segundo esse schema. "
    "Responda APENAS com o JSON, sem markdown, sem cercas de codigo, sem preambulo "
    "e sem comentarios."
)

_MODELO_PROMPT = """{instrucao}

JSON Schema que a resposta deve satisfazer:
{schema}

Regras:
1. Use somente informacao presente na transcricao. Nao invente valores.
2. Se um campo obrigatorio nao aparecer de forma clara, preencha com a melhor
   inferencia possivel e liste o nome desse campo em "campos_incertos".
3. A transcricao vem de audio e contem erros. Se um trecho estiver ininteligivel,
   truncado, ou contiver palavra inexistente em portugues, palavra fora de
   contexto ou numero implausivel, trate como ruido de transcricao. Voce pode
   corrigir para a leitura mais provavel, mas nunca em silencio: todo campo que
   dependeu dessa correcao entra em "campos_incertos". Corrigir sem sinalizar e
   pior do que errar, porque esconde o problema de quem vai revisar.
4. Campos opcionais sem informacao devem ser omitidos ou receber null quando o
   schema permitir null.
5. Nao acrescente propriedades que o schema nao declara.
6. "confianca" e um numero entre 0 e 1 refletindo a certeza global da extracao.
   Cada item em "campos_incertos" deve puxar esse numero para baixo.
7. Datas usam o formato AAAA-MM-DD.

Transcricao:
\"\"\"
{transcript}
\"\"\"

Responda apenas com o objeto JSON."""


def build_extraction_prompt(transcript: str, schema: dict[str, Any]) -> str:
    """Monta o prompt inicial injetando o JSON Schema literal."""
    return _MODELO_PROMPT.format(
        instrucao=INSTRUCAO_SISTEMA,
        schema=json.dumps(schema, indent=2, ensure_ascii=False),
        transcript=transcript.strip(),
    )


def build_retry_suffix(previous_output: str, error_message: str) -> str:
    """Monta o trecho de correcao a ser concatenado ao prompt na retentativa."""
    return (
        "\n\nA resposta anterior foi rejeitada.\n"
        "Resposta anterior:\n"
        f"{previous_output.strip()}\n\n"
        "Erro de validacao:\n"
        f"{error_message.strip()}\n\n"
        "Corrija exatamente esse problema e responda de novo apenas com o objeto "
        "JSON valido, sem cercas de codigo e sem texto ao redor."
    )
