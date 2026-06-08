"""Tests de carga de datasets y del reporte HTML."""

from __future__ import annotations

import pytest

from src.dataset import load_cases, run_dataset
from src.report import render_html
from src.types import ClaimVerdict, DetectionReport
from tests.conftest import ScriptedClient


def test_load_cases(tmp_path):
    p = tmp_path / "cases.jsonl"
    p.write_text(
        '{"answer": "a1", "source": "s1", "label": "clean"}\n'
        "\n"  # línea en blanco ignorada
        '{"answer": "a2"}\n',
        encoding="utf-8",
    )
    cases = load_cases(p)
    assert len(cases) == 2
    assert cases[0].answer == "a1" and cases[0].source == "s1" and cases[0].label == "clean"
    assert cases[1].answer == "a2" and cases[1].source == ""


def test_load_cases_falta_answer(tmp_path):
    p = tmp_path / "bad.jsonl"
    p.write_text('{"source": "x"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="answer"):
        load_cases(p)


def test_load_cases_json_invalido(tmp_path):
    p = tmp_path / "bad.jsonl"
    p.write_text("{no es json}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON inválido"):
        load_cases(p)


def test_run_dataset_devuelve_un_reporte_por_caso():
    from src.dataset import Case

    client = ScriptedClient(
        claims=["c1"],
        groundedness={"c1": {"entailment": "supported"}},
    )
    cases = [Case(answer="a", source="s"), Case(answer="b", source="s")]
    reports = run_dataset(client, cases, use_consistency=False)
    assert len(reports) == 2
    assert all(r.verdicts[0].label == "supported" for r in reports)


def test_render_html_incluye_claims_y_score():
    report = DetectionReport(
        answer="La respuesta auditada.",
        source="la fuente",
        verdicts=[
            ClaimVerdict(claim="claim ok", label="supported", reason="ok"),
            ClaimVerdict(claim="claim malo", label="hallucinated", reason="inventado"),
        ],
        methods=["groundedness"],
    )
    out = render_html([report])
    assert "claim ok" in out and "claim malo" in out
    assert "50%" in out  # score
    assert "<html" in out and "</html>" in out


def test_render_html_escapa_html():
    report = DetectionReport(
        answer="x",
        source="",
        verdicts=[ClaimVerdict(claim="<script>alert(1)</script>", label="supported")],
        methods=[],
    )
    out = render_html([report])
    assert "<script>alert(1)</script>" not in out
    assert "&lt;script&gt;" in out
