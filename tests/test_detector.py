"""Tests de la combinación de métodos y del flujo completo del detector."""

from __future__ import annotations

from src.detector import Detector, _combine
from src.types import ConsistencyResult, GroundednessResult
from tests.conftest import ScriptedClient


# --- reglas de combinación ------------------------------------------------- #

def test_combine_fuente_contradice_gana_sobre_consistencia():
    # Aunque la consistencia sea alta, si la fuente contradice → alucinado.
    label, _ = _combine(
        GroundednessResult(entailment="contradicted"),
        ConsistencyResult(support_rate=1.0, samples=5),
    )
    assert label == "hallucinated"


def test_combine_fuente_respalda():
    label, _ = _combine(GroundednessResult(entailment="supported"), None)
    assert label == "supported"


def test_combine_not_mentioned_delega_en_consistencia_alta():
    label, _ = _combine(
        GroundednessResult(entailment="not_mentioned"),
        ConsistencyResult(support_rate=1.0, samples=5),
    )
    assert label == "supported"


def test_combine_solo_consistencia_baja_es_alucinacion():
    label, _ = _combine(None, ConsistencyResult(support_rate=0.2, samples=5))
    assert label == "hallucinated"


def test_combine_consistencia_intermedia_es_no_verificable():
    label, _ = _combine(None, ConsistencyResult(support_rate=0.6, samples=5))
    assert label == "unverifiable"


def test_combine_sin_metodos_es_no_verificable():
    label, _ = _combine(None, None)
    assert label == "unverifiable"


def test_combine_solo_fuente_not_mentioned_es_no_verificable():
    label, _ = _combine(GroundednessResult(entailment="not_mentioned"), None)
    assert label == "unverifiable"


# --- flujo completo -------------------------------------------------------- #

def test_detect_con_fuente_marca_claim_contradicho():
    client = ScriptedClient(
        claims=["La Torre Eiffel mide 500 metros."],
        groundedness={"La Torre Eiffel mide 500 metros.": {"entailment": "contradicted"}},
    )
    report = Detector(client).detect(
        "La Torre Eiffel mide 500 metros.",
        source="La Torre Eiffel mide 330 metros.",
        use_consistency=False,
    )
    assert report.total == 1
    assert report.verdicts[0].label == "hallucinated"
    assert report.n_hallucinated == 1
    assert report.methods == ["groundedness"]


def test_detect_score_y_veredicto():
    client = ScriptedClient(
        claims=["Claim bueno.", "Claim inventado."],
        groundedness={
            "Claim bueno.": {"entailment": "supported"},
            "Claim inventado.": {"entailment": "contradicted"},
        },
    )
    report = Detector(client).detect("respuesta", source="fuente", use_consistency=False)
    assert report.n_supported == 1 and report.n_hallucinated == 1
    assert report.hallucination_score == 0.5  # 1 alucinado de 2 → 1.0/2
    assert report.verdict_label == "alta alucinación"


def test_detect_sin_fuente_usa_solo_consistencia():
    client = ScriptedClient(
        claims=["Hecho real.", "Hecho falso."],
        consistency={"Hecho real.": True, "Hecho falso.": False},
    )
    report = Detector(client, consistency_samples=4).detect("respuesta")  # sin source
    assert report.methods == ["self_consistency"]
    labels = {v.claim: v.label for v in report.verdicts}
    assert labels["Hecho real."] == "supported"
    assert labels["Hecho falso."] == "hallucinated"


def test_detect_reporta_progreso():
    client = ScriptedClient(claims=["a", "b"], consistency={"a": True, "b": True})
    seen = []
    Detector(client, consistency_samples=2).detect(
        "x", on_progress=lambda i, total, text: seen.append((i, total, text))
    )
    assert seen == [(0, 2, "a"), (1, 2, "b")]


def test_score_vacio_es_cero():
    client = ScriptedClient(claims=[])
    report = Detector(client).detect("respuesta sin claims", source="fuente")
    assert report.hallucination_score == 0.0
    assert report.verdict_label == "fiable"
