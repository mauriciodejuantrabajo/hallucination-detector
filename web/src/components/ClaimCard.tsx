import type { ClaimVerdict } from "@/lib/api"
import { cn } from "@/lib/utils"
import { CLAIM_STYLES } from "@/lib/verdict"

export function ClaimCard({ verdict }: { verdict: ClaimVerdict }) {
  const s = CLAIM_STYLES[verdict.label]
  const Icon = s.icon
  return (
    <div className={cn("rounded-lg border border-l-4 p-3 transition-colors", s.border, s.bg)}>
      <div className="flex items-start gap-2.5">
        <Icon className={cn("mt-0.5 size-4 shrink-0", s.text)} />
        <div className="min-w-0 flex-1">
          <span className={cn("text-[11px] font-semibold uppercase tracking-wide", s.text)}>
            {s.label}
          </span>
          <p className="mt-0.5 text-sm font-medium leading-snug">{verdict.claim}</p>
          {verdict.reason && (
            <p className="mt-1 text-xs text-muted-foreground">{verdict.reason}</p>
          )}
          {verdict.groundedness?.evidence && (
            <p className="mt-1 text-xs italic text-muted-foreground/80">
              Evidencia: &ldquo;{verdict.groundedness.evidence}&rdquo;
            </p>
          )}
          {verdict.consistency && verdict.groundedness?.entailment !== "contradicted" && verdict.groundedness?.entailment !== "supported" && (
            <div className="mt-1.5 flex items-center gap-2">
              <div className="h-1 flex-1 overflow-hidden rounded-full bg-muted">
                <div
                  className={cn(
                    "h-full rounded-full",
                    verdict.consistency.support_rate >= 0.8
                      ? "bg-emerald-500"
                      : verdict.consistency.support_rate < 0.5
                        ? "bg-red-500"
                        : "bg-amber-500"
                  )}
                  style={{ width: `${Math.round(verdict.consistency.support_rate * 100)}%` }}
                />
              </div>
              <span className="text-[11px] tabular-nums text-muted-foreground/80">
                {Math.round(verdict.consistency.support_rate * 100)}% · {verdict.consistency.samples} muestras
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
