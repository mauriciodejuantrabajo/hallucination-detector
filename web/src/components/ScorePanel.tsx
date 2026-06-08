import { CheckCircle2, HelpCircle, XCircle } from "lucide-react"

import type { Report } from "@/lib/api"
import { cn } from "@/lib/utils"
import { scoreBarColor, verdictBadge, verdictColor } from "@/lib/verdict"

// Cabecera del panel de resultados: el score grande, la barra animada y las tres
// estadísticas (respaldados / alucinados / no verificables) de un vistazo.
export function ScorePanel({ report }: { report: Report }) {
  const pct = Math.round(report.score * 100)
  return (
    <div>
      <div className="flex items-end justify-between">
        <div>
          <p className="text-xs uppercase tracking-wide text-muted-foreground">
            Score de alucinación
          </p>
          <p className={cn("text-4xl font-bold tabular-nums", verdictColor(report.verdict))}>
            {pct}%
          </p>
        </div>
        <span
          className={cn(
            "rounded-full px-3 py-1 text-sm font-semibold",
            verdictBadge(report.verdict)
          )}
        >
          {report.verdict}
        </span>
      </div>

      <div className="mt-3 h-2 overflow-hidden rounded-full bg-muted">
        <div
          className={cn("h-full rounded-full transition-all duration-700 ease-out", scoreBarColor(report.score))}
          style={{ width: `${pct}%` }}
        />
      </div>

      <div className="mt-4 grid grid-cols-3 gap-2">
        <Stat
          icon={CheckCircle2}
          value={report.counts.supported}
          label="respaldados"
          tone="text-emerald-400"
          ring="border-emerald-500/30 bg-emerald-500/5"
        />
        <Stat
          icon={XCircle}
          value={report.counts.hallucinated}
          label="alucinados"
          tone="text-red-400"
          ring="border-red-500/30 bg-red-500/5"
        />
        <Stat
          icon={HelpCircle}
          value={report.counts.unverifiable}
          label="no verif."
          tone="text-amber-400"
          ring="border-amber-500/30 bg-amber-500/5"
        />
      </div>

      <p className="mt-3 text-xs text-muted-foreground">
        {report.counts.total} afirmación(es) · métodos: {report.methods.join(", ") || "ninguno"}
      </p>
    </div>
  )
}

function Stat({
  icon: Icon,
  value,
  label,
  tone,
  ring,
}: {
  icon: typeof CheckCircle2
  value: number
  label: string
  tone: string
  ring: string
}) {
  return (
    <div className={cn("rounded-lg border p-2.5 text-center", ring)}>
      <Icon className={cn("mx-auto size-4", tone)} />
      <p className={cn("mt-1 text-2xl font-bold tabular-nums", tone)}>{value}</p>
      <p className="text-[11px] text-muted-foreground">{label}</p>
    </div>
  )
}
