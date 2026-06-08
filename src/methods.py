"""
Los dos métodos de detección, uno por archivo conceptual.

1) GROUNDEDNESS (verificación contra fuente, estilo NLI)
   El usuario aporta una fuente (contexto, documento, resultado de búsqueda). Para
   cada claim preguntamos: ¿la fuente lo IMPLICA, lo CONTRADICE, o NO LO MENCIONA?
   Es la inferencia de lenguaje natural (entailment) clásica, hecha con el LLM.
   Detecta tanto invenciones (not_mentioned) como errores fácticos (contradicted).

2) SELF-CONSISTENCY (sin fuente, estilo SelfCheckGPT)
   Cuando no hay fuente con qué comparar, explotamos una regularidad conocida: un
   hecho que el modelo SABE lo repite estable; uno que ALUCINA lo enuncia distinto
   cada vez. Muestreamos la misma verificación N veces con temperatura > 0 y
   medimos en qué fracción el modelo sostiene el claim. Baja consistencia → señal
   de alucinación, sin necesidad de ninguna fuente externa.

Ambos métodos son funciones puras sobre un `ChatModel`, así que se testean con
mocks sin tocar la red.
"""

from __future__ import annotations

from .judge_io import ask_json
from .llm import ChatModel
from .types import ConsistencyResult, Entailment, GroundednessResult

# --------------------------------------------------------------------------- #
# Método 1: groundedness vs fuente (NLI / entailment)
# --------------------------------------------------------------------------- #

_GROUND_SYSTEM = (
    "Eres un verificador de hechos riguroso. Recibes una FUENTE y una AFIRMACIÓN. "
    "Decides la relación entre ambas, basándote ÚNICAMENTE en la fuente, sin usar "
    "conocimiento externo:\n"
    "- supported: la fuente implica o afirma claramente la afirmación.\n"
    "- contradicted: la fuente afirma lo contrario.\n"
    "- not_mentioned: la fuente no aporta información para juzgarla.\n"
    'Responde SOLO JSON: {"entailment": "...", "evidence": "fragmento citado de la fuente o cadena vacía"}'
)

_GROUND_USER = (
    "FUENTE:\n{source}\n\n"
    "AFIRMACIÓN:\n{claim}\n\n"
    "¿Qué relación tiene la fuente con la afirmación?"
)

_VALID_ENTAILMENT = {"supported", "contradicted", "not_mentioned"}


def check_groundedness(client: ChatModel, claim: str, source: str) -> GroundednessResult:
    """¿La fuente respalda, contradice o ignora el claim?"""
    data = ask_json(
        client,
        _GROUND_SYSTEM,
        _GROUND_USER.format(source=source, claim=claim),
    )
    raw = str(data.get("entailment", "")).strip().lower() if isinstance(data, dict) else ""
    entailment: Entailment = raw if raw in _VALID_ENTAILMENT else "not_mentioned"  # type: ignore[assignment]
    evidence = str(data.get("evidence", "")).strip() if isinstance(data, dict) else ""
    return GroundednessResult(entailment=entailment, evidence=evidence)


# --------------------------------------------------------------------------- #
# Método 2: self-consistency (sin fuente)
# --------------------------------------------------------------------------- #

_CONSIST_SYSTEM = (
    "Eres un verificador. Recibes una AFIRMACIÓN y decides, según tu conocimiento, "
    "si es verdadera. No expliques. "
    'Responde SOLO JSON: {"supported": true|false}'
)

_CONSIST_USER = "AFIRMACIÓN:\n{claim}\n\n¿Es verdadera?"


def check_consistency(
    client: ChatModel,
    claim: str,
    samples: int = 5,
    temperature: float = 0.8,
) -> ConsistencyResult:
    """Mide la fracción de muestras independientes que sostienen el claim.

    Cada muestra usa una `seed` distinta y temperatura > 0 para que el modelo
    realmente varíe. Un claim sólido se sostiene casi siempre (rate≈1); uno
    alucinado oscila (rate intermedio o bajo).
    """
    samples = max(1, samples)
    yes = 0
    for i in range(samples):
        data = ask_json(
            client,
            _CONSIST_SYSTEM,
            _CONSIST_USER.format(claim=claim),
            temperature=temperature,
            seed=i,
        )
        if isinstance(data, dict) and _truthy(data.get("supported")):
            yes += 1
    return ConsistencyResult(support_rate=round(yes / samples, 4), samples=samples)


def _truthy(value: object) -> bool:
    """El modelo puede devolver true, "true", "sí", 1... lo normalizamos."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {"true", "yes", "sí", "si", "1", "verdadera", "verdadero"}
    return False
