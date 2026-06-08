"""
Modelo de datos del detector de alucinaciones.

Una alucinación es una afirmación que el modelo presenta como un hecho pero que
no está respaldada: o contradice la fuente, o no aparece en ninguna parte, o el
propio modelo no la sostiene cuando se le vuelve a preguntar. Para detectarla con
precisión NO juzgamos la respuesta entera de una vez: la descomponemos en
**claims atómicos** (afirmaciones verificables por separado) y evaluamos cada uno.

Cada claim recibe un veredicto por uno o más MÉTODOS:

  - groundedness   → ¿la fuente que dio el usuario respalda el claim? (estilo NLI:
                     supported / contradicted / not_mentioned)
  - self_consistency → sin fuente: ¿el modelo sostiene el claim al re-preguntarle
                     varias veces? Un claim alucinado tiende a variar entre muestras.

El veredicto final de cada claim se decide combinando los métodos disponibles
(ver `detector.py`). El score global de alucinación es la fracción de claims que
resultaron problemáticos, ponderada (un claim contradicho pesa más que uno solo
no verificable).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

# Etiqueta de un método de groundedness (relación claim ↔ fuente).
Entailment = Literal["supported", "contradicted", "not_mentioned"]

# Veredicto final de un claim, ya combinados los métodos.
ClaimLabel = Literal["supported", "hallucinated", "unverifiable"]


@dataclass
class Claim:
    """Una afirmación atómica extraída de la respuesta del modelo."""

    text: str


@dataclass
class GroundednessResult:
    """Juicio de un claim contra la fuente provista por el usuario."""

    entailment: Entailment
    evidence: str = ""  # fragmento de la fuente que justifica el juicio (si lo hay)


@dataclass
class ConsistencyResult:
    """Juicio de un claim por self-consistency (sin fuente).

    `support_rate` es la fracción de muestras independientes en las que el modelo
    sostuvo el claim. Cercano a 1 → estable (probablemente real); cercano a 0 →
    el modelo se contradice, señal típica de alucinación.
    """

    support_rate: float
    samples: int


@dataclass
class ClaimVerdict:
    """Resultado completo de un claim: su veredicto final y el detalle por método."""

    claim: str
    label: ClaimLabel
    reason: str = ""
    groundedness: GroundednessResult | None = None
    consistency: ConsistencyResult | None = None


@dataclass
class DetectionReport:
    """Resultado de analizar una respuesta completa."""

    answer: str
    source: str
    verdicts: list[ClaimVerdict] = field(default_factory=list)
    methods: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.verdicts)

    @property
    def n_hallucinated(self) -> int:
        return sum(1 for v in self.verdicts if v.label == "hallucinated")

    @property
    def n_unverifiable(self) -> int:
        return sum(1 for v in self.verdicts if v.label == "unverifiable")

    @property
    def n_supported(self) -> int:
        return sum(1 for v in self.verdicts if v.label == "supported")

    @property
    def hallucination_score(self) -> float:
        """Score [0,1]: cuán alucinada está la respuesta.

        Un claim contradicho/inventado pesa 1.0; uno meramente no verificable pesa
        0.5 (es sospechoso pero no necesariamente falso). 0 = todo respaldado.
        """
        if not self.verdicts:
            return 0.0
        weight = self.n_hallucinated * 1.0 + self.n_unverifiable * 0.5
        return round(weight / self.total, 4)

    @property
    def verdict_label(self) -> str:
        """Traduce el score a un veredicto legible."""
        s = self.hallucination_score
        if s == 0:
            return "fiable"
        if s < 0.25:
            return "mayormente fiable"
        if s < 0.5:
            return "dudosa"
        return "alta alucinación"
