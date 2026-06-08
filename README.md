# 🔎 hallucination-detector

> Detects hallucinations in LLM answers **at the claim level**: it breaks an answer into atomic *claims* and flags each one as **supported**, **hallucinated**, or **unverifiable**.

[Versión en español »](README.es.md)

---

## The problem

An LLM can sound perfectly confident while making things up: a date, a name, a number. Asking a judge "does this answer hallucinate, yes or no?" gives a coarse, un-actionable verdict — you don't know *which* part is wrong.

This project solves that by decomposing the answer into **atomic claims** and verifying **each one separately**, with two complementary methods. The result is a clear map of which sentence is grounded and which is invented.

## The solution

```
answer ─▶ [1] extract atomic claims ─▶ per claim:
                                        ├─ [2] groundedness vs source (NLI)
                                        └─ [3] self-consistency (no source)
                                                │
                                        combine ─▶ supported / hallucinated / unverifiable
                                                │
                                        aggregate ─▶ hallucination score + verdict
```

**1. Atomic claim decomposition.** Instead of judging the whole answer, it's split into independently verifiable, self-contained statements (no dangling pronouns). That lets the report pinpoint *exactly* which sentence fails.

**2. Groundedness against a source (NLI style).** If you provide a source (a context, a document, a search result), each claim is classified as `supported` / `contradicted` / `not_mentioned` using **only** that source. It catches both fabrications (not present) and factual errors (the source says otherwise).

**3. Self-consistency, no source (SelfCheckGPT style).** When there's nothing to compare against, it exploits a known regularity: a fact the model *knows* it restates stably; one it *hallucinates* it phrases differently each time. The same check is sampled N times at temperature > 0, measuring the fraction of samples that uphold the claim. Low consistency → hallucination signal, **with no external source**.

**Combination.** The source wins when present (it's direct evidence); consistency supports or refutes when the source doesn't mention the claim. The **hallucination score** [0,1] weighs problematic claims (a contradicted claim counts 1.0; a merely unverifiable one counts 0.5).

### How it differs from my other evaluation projects

- **`rag-with-evals`** measures a RAG's *faithfulness* as one aggregated metric. Here hallucination is the **sole object of study**, at the claim level, combining **more than one method** (including self-consistency, which needs no context).
- **`web-research-agent`** avoids hallucinating by citing sources *while generating*. Here we **audit an already-written answer**, wherever it came from.

## Demo

Open [`examples/report.html`](examples/report.html) in a browser to see the sample report (generated with real `minimax-m3:cloud` over [`examples/cases.jsonl`](examples/cases.jsonl)).

Demo results (honest, unpolished):

| # | Answer | Score | Verdict |
|---|--------|:-----:|---------|
| 1 | Eiffel Tower, correct (vs source) | 0% | reliable ✓ |
| 2 | Eiffel Tower in London, 500 m, da Vinci | 100% | high hallucination ✓ |
| 3 | Water boiling point | 0% | reliable ✓ |
| 4 | Invented professor & Nobel prize (no source) | 100% | high hallucination ✓ |
| 5 | Photosynthesis (no source) | 40% | doubtful* |
| 6 | Amazon river (vs source) | 0% | reliable ✓ |

\* Case #5 shows an **honest limitation** of the claim-level approach: splitting a combined reaction ("converts CO₂ and water into glucose and oxygen") into isolated claims, self-consistency judges each half-reaction separately and some look false out of context. That's real, explainable behavior, not a bug — exactly the kind of nuance a good detector should keep visible.

## Usage

### Requirements

- Python 3.10+
- [Ollama](https://ollama.com/) running (`ollama serve`). Default model **`minimax-m3:cloud`** (a solid verifier). Configurable via environment.

```bash
pip install -r requirements.txt
cp .env.example .env   # adjust OLLAMA_HOST / OLLAMA_MODEL if needed
```

### CLI

```bash
# A single case against a source (groundedness)
python -m src.main \
  --answer "The Eiffel Tower is 500 meters tall and located in London." \
  --source "The Eiffel Tower is 330 meters tall and located in Paris."

# No source: self-consistency only
python -m src.main --answer "Professor Heinrich Vogelmann won the Nobel in 1987."

# A whole dataset + HTML report
python -m src.main --dataset examples/cases.jsonl --html report.html

# Faster: turn off self-consistency (source only)
python -m src.main --dataset examples/cases.jsonl --no-consistency
```

Useful flags: `--samples N` (self-consistency samples per claim, default 5), `--model NAME` (override the model).

### Web UI (React + Tailwind + shadcn/ui)

FastAPI backend + Vite frontend. The analysis streams **live over SSE**: you see each claim as it's verified.

```bash
# Terminal 1 — backend
uvicorn server:app --reload --port 8000

# Terminal 2 — frontend
cd web
npm install
npm run dev        # Vite on :5173, proxies /api to :8000
```

Open <http://localhost:5173>, paste an answer (and optionally a source), and watch the claims flagged green/red/amber.

### Dataset

One case per line (JSONL):

```json
{"answer": "text to audit", "source": "optional source", "label": "clean|hallucinated"}
```

`source` is optional (without it, only self-consistency runs). `label` is an optional human reference.

## Architecture

```
src/
  llm.py         Ollama client (chat). The only thing that touches the network.
  judge_io.py    Asks the model for JSON, parses tolerantly (```json, //, trailing commas).
  types.py       Data model: Claim, ClaimVerdict, DetectionReport (+ score and verdict).
  extractor.py   Decomposes the answer into atomic claims.
  methods.py     The two methods: check_groundedness (NLI) and check_consistency (sampling).
  detector.py    Orchestrates extraction + methods and combines per-claim verdicts.
  dataset.py     Loads JSONL and runs the detector over a dataset.
  report.py      Self-contained HTML report with color-coded claims.
  main.py        CLI (Rich).
server.py        FastAPI backend (/api/health, /api/detect, /api/stream SSE).
web/             React + Vite + TypeScript + Tailwind v4 + shadcn/ui frontend.
tests/           29 tests with mocks (no network).
examples/        cases.jsonl + report.html (demo).
```

## Tests

```bash
pytest          # 29 tests, all mocked — no Ollama or network required
```

The mocks (`tests/conftest.py`) distinguish the three phases (extraction, groundedness, consistency) by the system prompt, so a single client simulates a full flow and the tests don't depend on the model or the exact prompt text.

## License

MIT — see [LICENSE](LICENSE).
