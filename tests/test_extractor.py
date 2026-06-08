"""Tests de la descomposición en claims atómicos."""

from __future__ import annotations

import json

from src.extractor import extract_claims
from tests.conftest import ScriptedClient


def test_extrae_lista_de_claims():
    client = ScriptedClient(claims=["La Tierra es redonda.", "El Sol es una estrella."])
    claims = extract_claims(client, "La Tierra es redonda y el Sol es una estrella.")
    assert [c.text for c in claims] == ["La Tierra es redonda.", "El Sol es una estrella."]


def test_respuesta_vacia_no_llama_al_modelo():
    client = ScriptedClient(claims=["no debería usarse"])
    assert extract_claims(client, "   ") == []
    assert client.calls == []


def test_deduplica_claims_repetidos():
    client = ScriptedClient(claims=["El agua moja.", "el agua moja.", "El cielo es azul."])
    claims = extract_claims(client, "texto")
    assert [c.text for c in claims] == ["El agua moja.", "El cielo es azul."]


def test_tolera_objeto_envuelto():
    class Wrapped(ScriptedClient):
        def chat(self, messages, temperature=0.0, seed=None):
            return json.dumps({"claims": ["Un claim."]})

    claims = extract_claims(Wrapped(), "texto")
    assert [c.text for c in claims] == ["Un claim."]
