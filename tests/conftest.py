"""
Mocks de cliente LLM para testear sin red.

El detector hace tres tipos de llamada (extraer claims, groundedness, consistency)
y cada una se distingue por el prompt de sistema. Los mocks miran ese prompt para
decidir qué devolver, de modo que un solo cliente sirve para un flujo completo.
"""

from __future__ import annotations

import json
from typing import Any


class ScriptedClient:
    """Cliente cuyo comportamiento se define por funciones según el rol del prompt.

    Se le pasan respuestas para cada fase. Para groundedness y consistency, las
    respuestas pueden depender del CLAIM (que viaja en el mensaje de usuario), así
    que aceptan callables `claim -> dict`.
    """

    def __init__(
        self,
        claims: list[str] | None = None,
        groundedness: dict[str, dict] | None = None,
        consistency: dict[str, bool] | None = None,
    ) -> None:
        self._claims = claims or []
        self._groundedness = groundedness or {}
        self._consistency = consistency or {}
        self.calls: list[dict[str, Any]] = []

    def chat(
        self,
        messages: list[dict[str, Any]],
        temperature: float = 0.0,
        seed: int | None = None,
    ) -> str:
        system = messages[0]["content"]
        user = messages[1]["content"]
        self.calls.append({"system": system, "user": user, "temperature": temperature, "seed": seed})

        if "afirmaciones atómicas" in system or "descompone" in system:
            return json.dumps(self._claims, ensure_ascii=False)

        if "verificador de hechos" in system:  # groundedness
            claim = _claim_in(user, self._groundedness)
            return json.dumps(self._groundedness.get(claim, {"entailment": "not_mentioned", "evidence": ""}))

        if "decides, según tu conocimiento" in system:  # consistency
            claim = _claim_in(user, self._consistency)
            return json.dumps({"supported": self._consistency.get(claim, True)})

        return "{}"


def _claim_in(user: str, table: dict) -> str:
    """Encuentra qué claim de la tabla aparece en el mensaje de usuario."""
    for claim in table:
        if claim in user:
            return claim
    return ""
