"""Fixtures e dublês compartilhados pelos testes. Nenhum teste usa rede."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def schema() -> dict[str, Any]:
    """Carrega o schema de exemplo versionado no repositorio."""
    caminho = RAIZ / "schemas" / "reuniao_equipe.json"
    return json.loads(caminho.read_text(encoding="utf-8"))


@pytest.fixture
def payload_valido() -> dict[str, Any]:
    """Payload minimo que satisfaz o schema de exemplo."""
    return {
        "tipo_registro": "reuniao_equipe",
        "data_referencia": "2026-08-03",
        "participantes": ["Ana", "Bruno"],
        "decisoes": ["Adiar a revisao do roteiro para a proxima semana."],
        "pendencias": [
            {"descricao": "Levantar os numeros do trimestre", "responsavel": "Ana", "prazo": None}
        ],
        "observacoes": [],
        "campos_incertos": ["data_referencia"],
        "confianca": 0.82,
    }


class FakeLLMClient:
    """Cliente de modelo que devolve respostas pre-definidas, em ordem."""

    def __init__(self, respostas: list[str]) -> None:
        self.respostas = list(respostas)
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        """Registra o prompt recebido e devolve a proxima resposta da fila."""
        self.prompts.append(prompt)
        if not self.respostas:
            raise AssertionError("O extrator pediu mais respostas do que o esperado.")
        return self.respostas.pop(0)
