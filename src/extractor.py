"""
Descomposición de una respuesta en *claims atómicos*.

Es el primer paso y el que hace que la detección sea precisa: en vez de preguntar
"¿esta respuesta alucina?" (juicio grueso y poco accionable), partimos la
respuesta en afirmaciones verificables por separado y juzgamos cada una. Así el
reporte puede señalar EXACTAMENTE qué frase está inventada.

Un buen claim atómico:
  - afirma UN solo hecho ("La Torre Eiffel mide 330 metros"),
  - es autónomo (resuelve pronombres: "ella" → "la Torre Eiffel"),
  - es verificable (no opiniones ni saludos ni meta-texto).
"""

from __future__ import annotations

from .judge_io import ask_json
from .llm import ChatModel
from .types import Claim

_SYSTEM = (
    "Eres un analista que descompone un texto en afirmaciones atómicas y "
    "verificables. Una afirmación atómica enuncia UN solo hecho, es autónoma "
    "(reemplaza pronombres por su referente explícito) y se puede comprobar como "
    "verdadera o falsa. Ignora opiniones, preguntas, saludos y texto de relleno. "
    "Responde SOLO con un arreglo JSON de strings, sin comentarios ni explicación."
)

_USER_TMPL = (
    "Descompón el siguiente texto en afirmaciones atómicas.\n\n"
    "TEXTO:\n{answer}\n\n"
    'Responde así: ["afirmación 1", "afirmación 2", ...]\n'
    "Si el texto no contiene ninguna afirmación verificable, responde []."
)


def extract_claims(client: ChatModel, answer: str) -> list[Claim]:
    """Parte una respuesta en claims atómicos usando el modelo."""
    if not answer.strip():
        return []
    data = ask_json(client, _SYSTEM, _USER_TMPL.format(answer=answer))
    items = _coerce_list(data)
    claims: list[Claim] = []
    seen: set[str] = set()
    for item in items:
        text = str(item).strip()
        key = text.lower()
        if text and key not in seen:
            seen.add(key)
            claims.append(Claim(text=text))
    return claims


def _coerce_list(data: object) -> list:
    """El modelo casi siempre devuelve una lista, pero a veces la envuelve."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("claims", "afirmaciones", "items", "facts"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []
