"""
Reporte HTML autocontenido del análisis.

Una sola página, sin dependencias externas: para cada respuesta auditada muestra
el score de alucinación con un veredicto, y la lista de claims coloreados —
verde = respaldado, rojo = alucinado, ámbar = no verificable — con el motivo y la
evidencia/consistencia de cada uno. Pensado para abrir en el navegador y para
adjuntar como demo del repo.
"""

from __future__ import annotations

import html
from pathlib import Path

from .types import ClaimVerdict, DetectionReport

_LABEL_STYLE = {
    "supported": ("#16331f", "#4ade80", "✓ respaldado"),
    "hallucinated": ("#3b1717", "#f87171", "✗ alucinado"),
    "unverifiable": ("#332b14", "#fbbf24", "? no verificable"),
}

_VERDICT_COLOR = {
    "fiable": "#4ade80",
    "mayormente fiable": "#a3e635",
    "dudosa": "#fbbf24",
    "alta alucinación": "#f87171",
}


def _claim_html(v: ClaimVerdict) -> str:
    bg, fg, badge = _LABEL_STYLE.get(v.label, ("#222", "#aaa", v.label))
    detail = ""
    if v.groundedness and v.groundedness.evidence:
        detail += (
            f'<div class="evidence">Evidencia: '
            f"&ldquo;{html.escape(v.groundedness.evidence)}&rdquo;</div>"
        )
    if v.consistency:
        c = v.consistency
        detail += (
            f'<div class="evidence">Consistencia: {c.support_rate:.0%} '
            f"de {c.samples} muestras</div>"
        )
    return (
        f'<div class="claim" style="background:{bg};border-left:4px solid {fg}">'
        f'<span class="badge" style="color:{fg}">{badge}</span>'
        f'<div class="claim-text">{html.escape(v.claim)}</div>'
        f'<div class="reason">{html.escape(v.reason)}</div>'
        f"{detail}"
        f"</div>"
    )


def _card_html(idx: int, r: DetectionReport) -> str:
    color = _VERDICT_COLOR.get(r.verdict_label, "#aaa")
    claims = "\n".join(_claim_html(v) for v in r.verdicts) or (
        '<div class="reason">Sin afirmaciones verificables.</div>'
    )
    methods = ", ".join(r.methods) or "ninguno"
    return f"""
    <section class="card">
      <div class="card-head">
        <h2>Respuesta #{idx}</h2>
        <div class="score" style="color:{color}">
          {r.hallucination_score:.0%} <span class="verdict">{html.escape(r.verdict_label)}</span>
        </div>
      </div>
      <div class="meta">
        {r.n_supported} respaldados · {r.n_hallucinated} alucinados ·
        {r.n_unverifiable} no verificables · métodos: {html.escape(methods)}
      </div>
      <details class="answer"><summary>Ver respuesta auditada</summary>
        <pre>{html.escape(r.answer)}</pre>
      </details>
      <div class="claims">{claims}</div>
    </section>
    """


def render_html(reports: list[DetectionReport], title: str = "Detector de alucinaciones") -> str:
    """Genera el HTML completo del reporte."""
    cards = "\n".join(_card_html(i, r) for i, r in enumerate(reports, 1))
    total_claims = sum(r.total for r in reports)
    total_hall = sum(r.n_hallucinated for r in reports)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
         background:#0b0d12; color:#e5e7eb; margin:0; padding:2rem; line-height:1.5; }}
  h1 {{ font-size:1.6rem; margin:0 0 .25rem; }}
  .sub {{ color:#9ca3af; margin:0 0 2rem; }}
  .card {{ background:#12151c; border:1px solid #232838; border-radius:14px;
          padding:1.25rem 1.5rem; margin-bottom:1.5rem; }}
  .card-head {{ display:flex; justify-content:space-between; align-items:baseline; }}
  .card-head h2 {{ font-size:1.1rem; margin:0; color:#cbd5e1; }}
  .score {{ font-size:1.5rem; font-weight:700; }}
  .verdict {{ font-size:.8rem; font-weight:500; opacity:.85; }}
  .meta {{ color:#8b93a7; font-size:.85rem; margin:.5rem 0 1rem; }}
  .answer {{ margin-bottom:1rem; }}
  .answer summary {{ cursor:pointer; color:#93c5fd; font-size:.85rem; }}
  .answer pre {{ white-space:pre-wrap; background:#0b0d12; border:1px solid #232838;
                border-radius:8px; padding:.75rem; color:#cbd5e1; font-size:.85rem; }}
  .claim {{ border-radius:8px; padding:.75rem 1rem; margin-bottom:.6rem; }}
  .badge {{ font-weight:700; font-size:.8rem; display:inline-block; margin-bottom:.25rem; }}
  .claim-text {{ font-weight:500; }}
  .reason {{ color:#aab2c5; font-size:.85rem; margin-top:.25rem; }}
  .evidence {{ color:#7c8499; font-size:.8rem; margin-top:.2rem; font-style:italic; }}
</style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <p class="sub">{len(reports)} respuesta(s) · {total_claims} afirmaciones analizadas ·
     {total_hall} alucinada(s)</p>
  {cards}
</body>
</html>
"""


def save_html(reports: list[DetectionReport], path: str | Path, **kwargs) -> None:
    Path(path).write_text(render_html(reports, **kwargs), encoding="utf-8")
