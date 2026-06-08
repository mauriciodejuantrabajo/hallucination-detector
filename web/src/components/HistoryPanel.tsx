import { Trash2, History as HistoryIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { HistoryEntry } from "@/lib/useHistory"
import { cn } from "@/lib/utils"
import { verdictColor } from "@/lib/verdict"

// Barra de historial: análisis recientes, clicables para volver a abrirlos. Cada
// entrada muestra el score con su color, un extracto de la respuesta y la hora.
export function HistoryPanel({
  entries,
  activeId,
  onOpen,
  onRemove,
  onClear,
}: {
  entries: HistoryEntry[]
  activeId: string | null
  onOpen: (e: HistoryEntry) => void
  onRemove: (id: string) => void
  onClear: () => void
}) {
  if (entries.length === 0) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 py-10 text-center text-sm text-muted-foreground">
        <HistoryIcon className="size-5 opacity-50" />
        <p>Tus análisis aparecerán aquí.</p>
      </div>
    )
  }

  return (
    <div className="flex h-full flex-col">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="flex items-center gap-1.5 text-sm font-semibold">
          <HistoryIcon className="size-4" /> Historial
        </h2>
        <Button variant="ghost" size="xs" onClick={onClear} className="text-muted-foreground">
          Limpiar
        </Button>
      </div>
      <div className="flex max-h-80 flex-col gap-1.5 overflow-y-auto pr-1">
        {entries.map((e) => (
          <button
            key={e.id}
            onClick={() => onOpen(e)}
            className={cn(
              "group flex items-start gap-2 rounded-lg border p-2 text-left transition-colors hover:bg-accent/50",
              activeId === e.id && "border-primary/50 bg-accent/40"
            )}
          >
            <span
              className={cn(
                "mt-0.5 shrink-0 text-sm font-bold tabular-nums",
                verdictColor(e.report.verdict)
              )}
            >
              {Math.round(e.report.score * 100)}%
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-xs">{e.answer || "(sin texto)"}</span>
              <span className="text-[11px] text-muted-foreground">
                {new Date(e.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
              </span>
            </span>
            <Trash2
              className="mt-0.5 size-3.5 shrink-0 text-muted-foreground opacity-0 transition-opacity hover:text-red-400 group-hover:opacity-100"
              onClick={(ev) => {
                ev.stopPropagation()
                onRemove(e.id)
              }}
            />
          </button>
        ))}
      </div>
    </div>
  )
}
