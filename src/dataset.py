"""
Carga de casos desde JSONL y ejecución del detector sobre un dataset entero.

Cada línea del JSONL es un caso a analizar:

    {"answer": "texto a auditar", "source": "fuente opcional", "label": "..."}

- `answer`  (obligatorio): la respuesta del modelo que queremos auditar.
- `source`  (opcional): la fuente contra la que verificar (activa groundedness).
- `label`   (opcional): etiqueta de referencia humana ("clean" / "hallucinated"),
            útil para mostrar si el detector acierta en el reporte de ejemplo.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .detector import Detector
from .llm import ChatModel
from .types import DetectionReport


@dataclass
class Case:
    answer: str
    source: str = ""
    label: str = ""  # referencia humana opcional


def load_cases(path: str | Path) -> list[Case]:
    """Lee un archivo JSONL (una línea = un caso)."""
    cases: list[Case] = []
    with open(path, encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSON inválido en {path}:{line_no}: {exc}") from exc
            if "answer" not in obj:
                raise ValueError(f"Falta 'answer' en {path}:{line_no}")
            cases.append(
                Case(
                    answer=str(obj["answer"]),
                    source=str(obj.get("source", "")),
                    label=str(obj.get("label", "")),
                )
            )
    return cases


def run_dataset(
    client: ChatModel,
    cases: list[Case],
    use_consistency: bool = True,
    consistency_samples: int = 5,
) -> list[DetectionReport]:
    """Corre el detector sobre cada caso y devuelve un reporte por caso."""
    detector = Detector(client, consistency_samples=consistency_samples)
    return [
        detector.detect(
            c.answer, source=c.source, use_consistency=use_consistency
        )
        for c in cases
    ]
