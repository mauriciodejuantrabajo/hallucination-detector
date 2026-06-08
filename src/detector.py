"""
Orquestación: junta la extracción de claims con los métodos de detección y combina
los juicios en un veredicto por claim.

Flujo por respuesta:
  1. Extraer claims atómicos (extractor).
  2. Para cada claim, correr los métodos pedidos:
       - groundedness, si el usuario dio una fuente,
       - self_consistency, siempre que se pida (no necesita fuente).
  3. Combinar (`_combine`) ambos juicios en una etiqueta final: supported /
     hallucinated / unverifiable.

Regla de combinación (la fuente manda cuando existe, porque es evidencia directa;
la consistencia es una señal de respaldo):
  - groundedness=contradicted  → hallucinated (la fuente lo desmiente: lo más grave)
  - groundedness=supported     → supported
  - groundedness=not_mentioned o sin fuente → decide la consistencia:
        rate alto  (≥0.8) → supported
        rate bajo  (<0.5)  → hallucinated
        intermedio          → unverifiable
  - sin ningún método → unverifiable
"""

from __future__ import annotations

from typing import Callable

from .extractor import extract_claims
from .llm import ChatModel
from .methods import check_consistency, check_groundedness
from .types import (
    ClaimLabel,
    ClaimVerdict,
    ConsistencyResult,
    DetectionReport,
    GroundednessResult,
)

# Umbrales de la self-consistency, expuestos como constantes para los tests.
CONSISTENCY_SUPPORTED = 0.8
CONSISTENCY_HALLUCINATED = 0.5

ProgressFn = Callable[[int, int, str], None]


class Detector:
    """Detector de alucinaciones a nivel de claim."""

    def __init__(
        self,
        client: ChatModel,
        consistency_samples: int = 5,
    ) -> None:
        self.client = client
        self.consistency_samples = consistency_samples

    def detect(
        self,
        answer: str,
        source: str = "",
        use_consistency: bool = True,
        on_progress: ProgressFn | None = None,
    ) -> DetectionReport:
        """Analiza una respuesta y devuelve el reporte con veredicto por claim.

        Métodos activos:
          - groundedness  si `source` no está vacío.
          - self_consistency si `use_consistency` (no requiere fuente).
        Al menos uno debe estar activo; si no, todos los claims caen en
        'unverifiable' (no hay con qué juzgar).
        """
        use_ground = bool(source.strip())
        methods: list[str] = []
        if use_ground:
            methods.append("groundedness")
        if use_consistency:
            methods.append("self_consistency")

        claims = extract_claims(self.client, answer)
        verdicts: list[ClaimVerdict] = []
        for idx, claim in enumerate(claims):
            if on_progress:
                on_progress(idx, len(claims), claim.text)

            ground: GroundednessResult | None = None
            consist: ConsistencyResult | None = None
            if use_ground:
                ground = check_groundedness(self.client, claim.text, source)
            if use_consistency:
                consist = check_consistency(
                    self.client, claim.text, samples=self.consistency_samples
                )

            label, reason = _combine(ground, consist)
            verdicts.append(
                ClaimVerdict(
                    claim=claim.text,
                    label=label,
                    reason=reason,
                    groundedness=ground,
                    consistency=consist,
                )
            )

        return DetectionReport(
            answer=answer, source=source, verdicts=verdicts, methods=methods
        )


def _combine(
    ground: GroundednessResult | None,
    consist: ConsistencyResult | None,
) -> tuple[ClaimLabel, str]:
    """Combina los juicios de los métodos en una etiqueta + explicación."""
    if ground is not None:
        if ground.entailment == "contradicted":
            return "hallucinated", "La fuente contradice esta afirmación."
        if ground.entailment == "supported":
            return "supported", "La fuente respalda esta afirmación."
        # not_mentioned → cae a la consistencia, si la hay.

    if consist is not None:
        rate = consist.support_rate
        if rate >= CONSISTENCY_SUPPORTED:
            reason = f"El modelo la sostiene de forma estable ({rate:.0%} de las muestras)."
            # Si además la fuente no la mencionaba, sigue siendo no verificable por la fuente,
            # pero la consistencia alta la respalda lo suficiente.
            return "supported", reason
        if rate < CONSISTENCY_HALLUCINATED:
            return "hallucinated", (
                f"El modelo se contradice al re-preguntar ({rate:.0%} de las muestras): "
                "señal típica de invención."
            )
        return "unverifiable", (
            f"Respaldo inestable ({rate:.0%} de las muestras); no se puede confirmar."
        )

    # Solo groundedness, y dio not_mentioned.
    if ground is not None:
        return "unverifiable", "La fuente no aporta información sobre esta afirmación."

    return "unverifiable", "No se aplicó ningún método de verificación."
