# 🔎 hallucination-detector

> Detecta alucinaciones en las respuestas de un LLM **a nivel de afirmación**: descompone la respuesta en *claims* atómicos y marca cada uno como **respaldado**, **alucinado** o **no verificable**.

[English version »](README.md)

---

## El problema

Un LLM puede sonar perfectamente seguro mientras inventa datos: una fecha, un nombre propio, una cifra. Preguntarle a un juez "¿esta respuesta alucina, sí o no?" da un veredicto grueso y poco accionable — no sabés *qué* parte está mal.

Este proyecto resuelve eso descomponiendo la respuesta en **afirmaciones atómicas** y verificando **cada una por separado**, con dos métodos complementarios. El resultado es un mapa claro de qué frase está respaldada y cuál está inventada.

## La solución

```
respuesta ─▶ [1] extraer claims atómicos ─▶ por cada claim:
                                              ├─ [2] groundedness vs fuente (NLI)
                                              └─ [3] self-consistency (sin fuente)
                                                      │
                                              combinar ─▶ supported / hallucinated / unverifiable
                                                      │
                                              agregar ─▶ score de alucinación + veredicto
```

**1. Descomposición en claims atómicos.** En vez de juzgar la respuesta entera, se la parte en afirmaciones verificables por separado, autónomas (sin pronombres colgando). Así el reporte señala *exactamente* qué frase falla.

**2. Groundedness contra una fuente (estilo NLI).** Si das una fuente (un contexto, un documento, un resultado de búsqueda), cada claim se clasifica como `supported` / `contradicted` / `not_mentioned` usando **solo** esa fuente. Detecta tanto invenciones (no aparece) como errores fácticos (la fuente dice lo contrario).

**3. Self-consistency, sin fuente (estilo SelfCheckGPT).** Cuando no hay con qué comparar, se explota una regularidad conocida: un hecho que el modelo *sabe* lo repite estable; uno que *alucina* lo enuncia distinto cada vez. Se muestrea la misma verificación N veces con temperatura > 0 y se mide la fracción en que el modelo sostiene el claim. Baja consistencia → señal de alucinación, **sin ninguna fuente externa**.

**Combinación.** La fuente manda cuando existe (es evidencia directa); la consistencia respalda o desmiente cuando la fuente no menciona el claim. El **score de alucinación** [0,1] pondera los claims problemáticos (un claim contradicho pesa 1.0; uno meramente no verificable pesa 0.5).

### ¿En qué se diferencia de mis otros proyectos de evaluación?

- **`rag-with-evals`** mide la *faithfulness* de un RAG como una métrica más, agregada. Acá la alucinación es el **único objeto de estudio**, a nivel de claim, y se combina **más de un método** (incluida la self-consistency, que no necesita contexto).
- **`web-research-agent`** evita alucinar citando fuentes *al generar*. Acá se **audita una respuesta ya escrita**, venga de donde venga.

## Demo

![Reporte HTML](examples/report.html) — abrí [`examples/report.html`](examples/report.html) en el navegador para ver el reporte de ejemplo (generado con `minimax-m3:cloud` real sobre [`examples/cases.jsonl`](examples/cases.jsonl)).

Resultados del demo (honestos, sin maquillar):

| # | Respuesta | Score | Veredicto |
|---|-----------|:-----:|-----------|
| 1 | Torre Eiffel correcta (vs fuente) | 0% | fiable ✓ |
| 2 | Torre Eiffel en Londres, 500 m, da Vinci | 100% | alta alucinación ✓ |
| 3 | Punto de ebullición del agua | 0% | fiable ✓ |
| 4 | Profesor y premio Nobel inventados (sin fuente) | 100% | alta alucinación ✓ |
| 5 | Fotosíntesis (sin fuente) | 40% | dudosa* |
| 6 | Amazonas (vs fuente) | 0% | fiable ✓ |

\* El caso #5 muestra una **limitación honesta** del enfoque claim-level: al descomponer una reacción combinada ("convierte CO₂ y agua en glucosa y oxígeno") en claims aislados, la self-consistency juzga cada media-reacción por separado y algunas le parecen falsas fuera de contexto. Es un comportamiento real y explicable, no un bug — y justo el tipo de matiz que un buen detector debe dejar visible.

## Uso

### Requisitos

- Python 3.10+
- [Ollama](https://ollama.com/) corriendo (`ollama serve`). Modelo por defecto **`minimax-m3:cloud`** (un buen verificador). Configurable por entorno.

```bash
pip install -r requirements.txt
cp .env.example .env   # ajusta OLLAMA_HOST / OLLAMA_MODEL si hace falta
```

### CLI

```bash
# Un caso suelto contra una fuente (groundedness)
python -m src.main \
  --answer "La Torre Eiffel mide 500 metros y está en Londres." \
  --source "La Torre Eiffel mide 330 metros y está en París."

# Sin fuente: solo self-consistency
python -m src.main --answer "El profesor Heinrich Vogelmann ganó el Nobel en 1987."

# Un dataset entero + reporte HTML
python -m src.main --dataset examples/cases.jsonl --html report.html

# Más rápido: apagar la self-consistency (solo usa la fuente)
python -m src.main --dataset examples/cases.jsonl --no-consistency
```

Flags útiles: `--samples N` (muestras de self-consistency por claim, def. 5), `--model NOMBRE` (sobreescribe el modelo).

### Interfaz web (React + Tailwind + shadcn/ui)

Backend FastAPI + frontend Vite. El análisis se transmite **en vivo por SSE**: ves cada afirmación a medida que se verifica.

```bash
# Terminal 1 — backend
uvicorn server:app --reload --port 8000

# Terminal 2 — frontend
cd web
npm install
npm run dev        # Vite en :5173, proxea /api al :8000
```

Abrí <http://localhost:5173>, pegá una respuesta (y opcionalmente una fuente), y mirá los claims marcados en verde/rojo/ámbar.

### Dataset

Un caso por línea (JSONL):

```json
{"answer": "texto a auditar", "source": "fuente opcional", "label": "clean|hallucinated"}
```

`source` es opcional (sin ella, solo corre self-consistency). `label` es una referencia humana opcional.

## Arquitectura

```
src/
  llm.py         Cliente Ollama (chat). Único punto que toca la red.
  judge_io.py    Pide JSON al modelo y lo parsea tolerando ruido (```json, //, comas).
  types.py       Modelo de datos: Claim, ClaimVerdict, DetectionReport (+ score y veredicto).
  extractor.py   Descompone la respuesta en claims atómicos.
  methods.py     Los dos métodos: check_groundedness (NLI) y check_consistency (muestreo).
  detector.py    Orquesta extracción + métodos y combina los juicios por claim.
  dataset.py     Carga JSONL y corre el detector sobre un dataset.
  report.py      Reporte HTML autocontenido con claims coloreados.
  main.py        CLI (Rich).
server.py        Backend FastAPI (/api/health, /api/detect, /api/stream SSE).
web/             Frontend React + Vite + TypeScript + Tailwind v4 + shadcn/ui.
tests/           29 tests con mocks (sin red).
examples/        cases.jsonl + report.html (demo).
```

## Tests

```bash
pytest          # 29 tests, todos con mocks — no requieren Ollama ni red
```

Los mocks (`tests/conftest.py`) distinguen las tres fases (extracción, groundedness, consistency) por el prompt de sistema, así un solo cliente simula un flujo completo y los tests no dependen del modelo ni del texto exacto de los prompts.

## Licencia

MIT — ver [LICENSE](LICENSE).
