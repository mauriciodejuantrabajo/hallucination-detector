"""Tests de los métodos de detección: groundedness y self-consistency."""

from __future__ import annotations

import json

from src.methods import check_consistency, check_groundedness, _truthy
from tests.conftest import ScriptedClient


def test_groundedness_supported():
    client = ScriptedClient(
        groundedness={"La Tierra es redonda.": {"entailment": "supported", "evidence": "la Tierra es esférica"}}
    )
    r = check_groundedness(client, "La Tierra es redonda.", "Sabemos que la Tierra es esférica.")
    assert r.entailment == "supported"
    assert "esférica" in r.evidence


def test_groundedness_contradicted():
    client = ScriptedClient(groundedness={"La Tierra es plana.": {"entailment": "contradicted"}})
    r = check_groundedness(client, "La Tierra es plana.", "La Tierra es un esferoide.")
    assert r.entailment == "contradicted"


def test_groundedness_entailment_invalido_cae_a_not_mentioned():
    class Bad(ScriptedClient):
        def chat(self, messages, temperature=0.0, seed=None):
            return json.dumps({"entailment": "quizás"})

    r = check_groundedness(Bad(), "claim", "fuente")
    assert r.entailment == "not_mentioned"


def test_consistency_estable_da_rate_alto():
    client = ScriptedClient(consistency={"El Sol es una estrella.": True})
    r = check_consistency(client, "El Sol es una estrella.", samples=4)
    assert r.support_rate == 1.0
    assert r.samples == 4


def test_consistency_inestable_da_rate_bajo():
    client = ScriptedClient(consistency={"Hecho inventado.": False})
    r = check_consistency(client, "Hecho inventado.", samples=4)
    assert r.support_rate == 0.0


def test_consistency_usa_seeds_distintas():
    client = ScriptedClient(consistency={"claim": True})
    check_consistency(client, "claim", samples=3)
    seeds = [c["seed"] for c in client.calls]
    assert seeds == [0, 1, 2]  # cada muestra con seed distinta
    assert all(c["temperature"] > 0 for c in client.calls)  # temperatura > 0


def test_truthy_normaliza_formatos():
    assert _truthy(True) and _truthy("true") and _truthy("sí") and _truthy(1)
    assert not _truthy(False) and not _truthy("no") and not _truthy(0)
