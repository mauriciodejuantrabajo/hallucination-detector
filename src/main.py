"""
CLI del detector de alucinaciones.

Audita respuestas de un LLM a nivel de afirmación: las descompone en claims
atómicos y marca cada uno como respaldado / alucinado / no verificable, usando
verificación contra fuente (groundedness) y/o self-consistency.

Uso:
    # Un caso suelto contra una fuente:
    python -m src.main --answer "La Torre Eiffel mide 330 m." --source "La Torre Eiffel mide 330 metros."

    # Sin fuente, solo self-consistency:
    python -m src.main --answer "El río más largo del mundo es el Amazonas."

    # Un dataset entero + reporte HTML:
    python -m src.main --dataset examples/cases.jsonl --html report.html

    # Apagar la self-consistency (más rápido; solo usa la fuente):
    python -m src.main --dataset examples/cases.jsonl --no-consistency

Necesita Ollama corriendo (`ollama serve`). Modelo por defecto minimax-m3:cloud.
"""

from __future__ import annotations

import argparse
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from .dataset import Case, load_cases, run_dataset
from .llm import LLMError, OllamaClient
from .report import save_html
from .types import DetectionReport

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

console = Console()

_LABEL_MARK = {
    "supported": "[green]✓ respaldado[/]",
    "hallucinated": "[red]✗ alucinado[/]",
    "unverifiable": "[yellow]? no verif.[/]",
}

_VERDICT_STYLE = {
    "fiable": "green",
    "mayormente fiable": "green",
    "dudosa": "yellow",
    "alta alucinación": "red",
}


def _print_report(idx: int, r: DetectionReport) -> None:
    style = _VERDICT_STYLE.get(r.verdict_label, "white")
    console.print(
        f"\n[bold]Respuesta #{idx}[/bold] — "
        f"score [bold {style}]{r.hallucination_score:.0%}[/] "
        f"[{style}]({r.verdict_label})[/] · métodos: {', '.join(r.methods) or 'ninguno'}"
    )
    if not r.verdicts:
        console.print("[dim]Sin afirmaciones verificables.[/dim]")
        return
    table = Table(show_lines=False, expand=True)
    table.add_column("Afirmación", overflow="fold")
    table.add_column("Veredicto", width=14)
    table.add_column("Motivo", overflow="fold", style="dim")
    for v in r.verdicts:
        table.add_row(v.claim, _LABEL_MARK.get(v.label, v.label), v.reason)
    console.print(table)


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Detecta alucinaciones en respuestas de un LLM, claim por claim."
    )
    parser.add_argument("--answer", help="Respuesta suelta a auditar.")
    parser.add_argument("--source", default="", help="Fuente contra la que verificar (activa groundedness).")
    parser.add_argument("--dataset", help="Dataset JSONL (alternativa a --answer).")
    parser.add_argument("--no-consistency", action="store_true", help="Desactiva la self-consistency.")
    parser.add_argument("--samples", type=int, default=5, help="Muestras de self-consistency por claim.")
    parser.add_argument("--model", help="Sobreescribe el modelo.")
    parser.add_argument("--html", help="Exporta el reporte HTML (opcional).")
    args = parser.parse_args(argv)

    if not args.answer and not args.dataset:
        parser.error("Indica --answer o --dataset.")

    client = OllamaClient(model=args.model) if args.model else OllamaClient()

    if args.dataset:
        try:
            cases = load_cases(args.dataset)
        except ValueError as exc:
            console.print(f"[red]Error de dataset:[/red] {exc}")
            return 1
    else:
        cases = [Case(answer=args.answer, source=args.source)]

    console.print(
        f"[green]✓[/green] {len(cases)} caso(s) · modelo [bold]{client.model}[/bold] · "
        f"self-consistency [bold]{'off' if args.no_consistency else f'{args.samples} muestras'}[/bold]"
    )

    try:
        reports = run_dataset(
            client,
            cases,
            use_consistency=not args.no_consistency,
            consistency_samples=args.samples,
        )
    except LLMError as exc:
        console.print(f"[red]Error de Ollama:[/red] {exc}")
        return 1

    for i, r in enumerate(reports, 1):
        _print_report(i, r)

    if args.html:
        save_html(reports, args.html)
        console.print(f"\n[green]✓[/green] Reporte HTML guardado en [bold]{args.html}[/bold]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
