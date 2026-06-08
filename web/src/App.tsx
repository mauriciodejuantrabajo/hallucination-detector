import { useMemo, useState } from "react"
import {
  Check,
  Copy,
  Loader2,
  ScanSearch,
  Sparkles,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Card, CardContent } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { ClaimCard } from "@/components/ClaimCard"
import { ScorePanel } from "@/components/ScorePanel"
import { HistoryPanel } from "@/components/HistoryPanel"
import { detectStream, type ClaimLabel, type Report } from "@/lib/api"
import { useHistory, type HistoryEntry } from "@/lib/useHistory"
import { cn } from "@/lib/utils"

const EXAMPLE = {
  answer:
    "La Torre Eiffel está en Londres y mide 500 metros. La diseñó Leonardo da Vinci en 1889.",
  source:
    "La Torre Eiffel es una torre de hierro ubicada en París, Francia. Su altura es de 330 metros. Fue diseñada por la empresa de Gustave Eiffel e inaugurada en 1889.",
}

type Filter = "all" | ClaimLabel

const FILTERS: { value: Filter; label: string }[] = [
  { value: "all", label: "Todos" },
  { value: "hallucinated", label: "Alucinados" },
  { value: "supported", label: "Respaldados" },
  { value: "unverifiable", label: "No verif." },
]

export default function App() {
  const [answer, setAnswer] = useState("")
  const [source, setSource] = useState("")
  const [useConsistency, setUseConsistency] = useState(true)
  const [running, setRunning] = useState(false)
  const [progress, setProgress] = useState<{ index: number; total: number; claim: string } | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState<Filter>("all")
  const [activeId, setActiveId] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const history = useHistory()

  async function run() {
    if (!answer.trim() || running) return
    setRunning(true)
    setReport(null)
    setError(null)
    setProgress(null)
    setActiveId(null)
    setFilter("all")
    try {
      await detectStream(
        { answer, source, useConsistency, samples: 5 },
        {
          onProgress: (p) => setProgress(p),
          onFinal: (r) => {
            setReport(r)
            const id = history.add(answer, source, r)
            setActiveId(id)
          },
          onError: (m) => setError(m),
        }
      )
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error de conexión con el servidor.")
    } finally {
      setRunning(false)
      setProgress(null)
    }
  }

  function loadExample() {
    setAnswer(EXAMPLE.answer)
    setSource(EXAMPLE.source)
    setReport(null)
    setError(null)
    setActiveId(null)
  }

  function openFromHistory(e: HistoryEntry) {
    setAnswer(e.answer)
    setSource(e.source)
    setReport(e.report)
    setError(null)
    setActiveId(e.id)
    setFilter("all")
  }

  async function copyReport() {
    if (!report) return
    await navigator.clipboard.writeText(JSON.stringify(report, null, 2))
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  const filtered = useMemo(() => {
    if (!report) return []
    if (filter === "all") return report.verdicts
    return report.verdicts.filter((v) => v.label === filter)
  }, [report, filter])

  return (
    <div className="min-h-screen bg-background">
      <div className="mx-auto max-w-6xl px-4 py-8">
        <header className="mb-6">
          <h1 className="flex items-center gap-3 text-3xl font-bold tracking-tight">
            <span className="grid size-11 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 via-violet-500 to-fuchsia-500 shadow-lg shadow-violet-500/30">
              <ScanSearch className="size-6 text-white" />
            </span>
            <span className="text-gradient">Detector de alucinaciones</span>
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
            Descompone una respuesta de un LLM en afirmaciones atómicas y marca cada una como{" "}
            <span className="font-medium text-emerald-400">respaldada</span>,{" "}
            <span className="font-medium text-red-400">alucinada</span> o{" "}
            <span className="font-medium text-amber-400">no verificable</span> — con{" "}
            <em>groundedness</em> contra una fuente y <em>self-consistency</em>.
          </p>
        </header>

        <div className="grid items-start gap-4 lg:grid-cols-2">
          {/* Columna izquierda: entrada + historial */}
          <div className="space-y-4">
          <Card className="glass">
            <CardContent className="space-y-4">
              <div>
                <label className="mb-1.5 block text-sm font-medium">Respuesta a auditar</label>
                <Textarea
                  placeholder="Pega aquí la respuesta del modelo que quieres verificar…"
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  className="min-h-36"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">
                  Fuente{" "}
                  <span className="font-normal text-muted-foreground">
                    (opcional — activa la verificación contra fuente)
                  </span>
                </label>
                <Textarea
                  placeholder="Contexto, documento o resultado de búsqueda contra el que verificar…"
                  value={source}
                  onChange={(e) => setSource(e.target.value)}
                  className="min-h-28"
                />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="flex items-center gap-2 text-sm text-muted-foreground">
                  <input
                    type="checkbox"
                    checked={useConsistency}
                    onChange={(e) => setUseConsistency(e.target.checked)}
                    className="size-4 accent-primary"
                  />
                  Self-consistency (5 muestras)
                </label>
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" onClick={loadExample} disabled={running}>
                    <Sparkles className="size-4" /> Ejemplo
                  </Button>
                  <Button
                    onClick={run}
                    disabled={running || !answer.trim()}
                    className="bg-gradient-to-r from-indigo-500 to-violet-500 text-white shadow-lg shadow-violet-500/25 hover:from-indigo-500/90 hover:to-violet-500/90"
                  >
                    {running ? (
                      <>
                        <Loader2 className="size-4 animate-spin" /> Analizando…
                      </>
                    ) : (
                      <>
                        <ScanSearch className="size-4" /> Analizar
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Historial, debajo del formulario (aprovecha el espacio de la columna) */}
          {history.entries.length > 0 && (
            <Card className="glass">
              <CardContent>
                <HistoryPanel
                  entries={history.entries}
                  activeId={activeId}
                  onOpen={openFromHistory}
                  onRemove={history.remove}
                  onClear={history.clear}
                />
              </CardContent>
            </Card>
          )}
          </div>

          {/* Columna derecha: resultado */}
          <Card className="glass self-start">
            <CardContent>
              {error ? (
                <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-4 text-sm text-red-300">
                  {error}
                </div>
              ) : running ? (
                <RunningState progress={progress} />
              ) : report ? (
                <div className="space-y-4">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1">
                      <ScorePanel report={report} />
                    </div>
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      onClick={copyReport}
                      title="Copiar reporte (JSON)"
                    >
                      {copied ? <Check className="size-4 text-emerald-400" /> : <Copy className="size-4" />}
                    </Button>
                  </div>

                  {report.verdicts.length > 0 && (
                    <>
                      <Separator />
                      <div className="flex flex-wrap gap-1.5">
                        {FILTERS.map((f) => {
                          const count =
                            f.value === "all"
                              ? report.verdicts.length
                              : report.verdicts.filter((v) => v.label === f.value).length
                          return (
                            <button
                              key={f.value}
                              onClick={() => setFilter(f.value)}
                              className={cn(
                                "rounded-full border px-2.5 py-0.5 text-xs transition-colors",
                                filter === f.value
                                  ? "border-primary/50 bg-accent text-foreground"
                                  : "text-muted-foreground hover:bg-accent/50"
                              )}
                            >
                              {f.label} {count}
                            </button>
                          )
                        })}
                      </div>
                      <div className="space-y-2">
                        {filtered.map((v, i) => (
                          <ClaimCard key={i} verdict={v} />
                        ))}
                      </div>
                    </>
                  )}
                  {report.verdicts.length === 0 && (
                    <p className="text-sm text-muted-foreground">
                      No se encontraron afirmaciones verificables en la respuesta.
                    </p>
                  )}
                </div>
              ) : (
                <EmptyState />
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-16 text-center">
      <div className="rounded-full bg-gradient-to-br from-indigo-500/20 to-fuchsia-500/20 p-4 ring-1 ring-violet-500/30">
        <ScanSearch className="size-7 text-violet-300" />
      </div>
      <p className="text-sm text-muted-foreground">
        Pega una respuesta y pulsa <span className="font-medium text-foreground">Analizar</span>.
        <br />
        El resultado aparecerá aquí, afirmación por afirmación.
      </p>
    </div>
  )
}

function RunningState({
  progress,
}: {
  progress: { index: number; total: number; claim: string } | null
}) {
  const pct = progress && progress.total > 0 ? ((progress.index + 1) / progress.total) * 100 : 0
  return (
    <div className="flex flex-col items-center justify-center gap-4 py-16 text-center">
      <Loader2 className="size-7 animate-spin text-primary" />
      {progress ? (
        <div className="w-full max-w-xs">
          <p className="text-sm text-muted-foreground">
            Verificando afirmación {progress.index + 1} de {progress.total}
          </p>
          <p className="mt-1 truncate text-xs text-foreground">&ldquo;{progress.claim}&rdquo;</p>
          <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted">
            <div
              className="h-full rounded-full bg-primary transition-all duration-300"
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">Descomponiendo la respuesta en afirmaciones…</p>
      )}
    </div>
  )
}
