"""
Backend HTTP del detector de alucinaciones (FastAPI).

Expone el detector a un frontend web (React + shadcn/Tailwind). Como cada análisis
puede tardar (extrae claims + verifica cada uno con varias llamadas al modelo),
el endpoint principal transmite el progreso EN VIVO por SSE: emite cada claim a
medida que se resuelve y, al final, el resumen con el score.

    GET  /api/health           → ping simple.
    POST /api/detect           → análisis completo en un solo JSON (sin streaming).
    GET  /api/stream?...        → análisis con progreso en vivo (Server-Sent Events).

Ejecutar:
    uvicorn server:app --reload --port 8000
"""

from __future__ import annotations

import json
import queue
import threading
from dataclasses import asdict
from typing import Iterator

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from src.detector import Detector
from src.llm import LLMError, OllamaClient
from src.types import DetectionReport

load_dotenv()

app = FastAPI(title="Hallucination Detector API")

# El frontend de Vite corre en otro puerto (5173) durante el desarrollo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class DetectRequest(BaseModel):
    answer: str
    source: str = ""
    use_consistency: bool = True
    samples: int = 5


def _report_dict(r: DetectionReport) -> dict:
    """Serializa el reporte (incluye los resultados por método de cada claim)."""
    return {
        "answer": r.answer,
        "source": r.source,
        "methods": r.methods,
        "score": r.hallucination_score,
        "verdict": r.verdict_label,
        "counts": {
            "supported": r.n_supported,
            "hallucinated": r.n_hallucinated,
            "unverifiable": r.n_unverifiable,
            "total": r.total,
        },
        "verdicts": [asdict(v) for v in r.verdicts],
    }


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/detect")
def detect(req: DetectRequest) -> dict:
    """Análisis completo, sin streaming."""
    try:
        detector = Detector(OllamaClient(), consistency_samples=req.samples)
        report = detector.detect(
            req.answer, source=req.source, use_consistency=req.use_consistency
        )
    except LLMError as exc:
        return {"error": str(exc)}
    return _report_dict(report)


@app.get("/api/stream")
def stream(
    answer: str,
    source: str = "",
    use_consistency: bool = True,
    samples: int = 5,
) -> StreamingResponse:
    """Análisis con progreso en vivo: un evento por claim resuelto + el resumen final."""

    def generate() -> Iterator[str]:
        events: queue.Queue = queue.Queue()
        SENTINEL = object()

        def on_progress(idx: int, total: int, text: str) -> None:
            events.put({"_progress": True, "index": idx, "total": total, "claim": text})

        def worker() -> None:
            try:
                detector = Detector(OllamaClient(), consistency_samples=samples)
                report = detector.detect(
                    answer,
                    source=source,
                    use_consistency=use_consistency,
                    on_progress=on_progress,
                )
                events.put({"_final": True, **_report_dict(report)})
            except LLMError as exc:
                events.put({"_error": True, "message": str(exc)})
            except Exception as exc:  # noqa: BLE001 — reportamos cualquier fallo al cliente
                events.put({"_error": True, "message": f"Error inesperado: {exc}"})
            finally:
                events.put(SENTINEL)

        threading.Thread(target=worker, daemon=True).start()

        while True:
            item = events.get()
            if item is SENTINEL:
                break
            if item.get("_final"):
                yield _sse("final", item)
            elif item.get("_error"):
                yield _sse("error", item)
            else:
                yield _sse("progress", item)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
