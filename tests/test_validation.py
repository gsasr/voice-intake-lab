"""Testes do contrato: o schema precisa aceitar e rejeitar o que deve."""

from __future__ import annotations

from typing import Any

import pytest
from jsonschema import ValidationError, validate


def test_payload_valido_passa(schema: dict[str, Any], payload_valido: dict[str, Any]) -> None:
    """Um payload completo e bem tipado passa na validacao."""
    validate(instance=payload_valido, schema=schema)


def test_campo_extra_falha(schema: dict[str, Any], payload_valido: dict[str, Any]) -> None:
    """Propriedade nao declarada e rejeitada por additionalProperties: false."""
    payload = dict(payload_valido)
    payload["campo_inventado"] = "valor qualquer"

    with pytest.raises(ValidationError):
        validate(instance=payload, schema=schema)


def test_sem_campo_obrigatorio_falha(
    schema: dict[str, Any], payload_valido: dict[str, Any]
) -> None:
    """A ausencia de um campo required derruba a validacao."""
    payload = dict(payload_valido)
    del payload["confianca"]

    with pytest.raises(ValidationError):
        validate(instance=payload, schema=schema)


def test_confianca_fora_do_intervalo_falha(
    schema: dict[str, Any], payload_valido: dict[str, Any]
) -> None:
    """A confianca precisa ficar entre 0 e 1."""
    payload = dict(payload_valido)
    payload["confianca"] = 1.4

    with pytest.raises(ValidationError):
        validate(instance=payload, schema=schema)
