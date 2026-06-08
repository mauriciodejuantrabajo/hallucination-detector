// Cliente del backend del detector de alucinaciones.
//
// El análisis se sigue en vivo por SSE (/api/stream): mientras el backend resuelve
// cada claim emite eventos `progress`, y al terminar manda el `final` con el reporte
// completo. Usamos fetch + ReadableStream en vez de EventSource para poder pasar
// parámetros largos por querystring sin límite de URL incómodo y manejar el cierre.

export type ClaimLabel = "supported" | "hallucinated" | "unverifiable"

export interface Groundedness {
  entailment: "supported" | "contradicted" | "not_mentioned"
  evidence: string
}

export interface Consistency {
  support_rate: number
  samples: number
}

export interface ClaimVerdict {
  claim: string
  label: ClaimLabel
  reason: string
  groundedness: Groundedness | null
  consistency: Consistency | null
}

export interface Report {
  answer: string
  source: string
  methods: string[]
  score: number
  verdict: string
  counts: { supported: number; hallucinated: number; unverifiable: number; total: number }
  verdicts: ClaimVerdict[]
}

export interface DetectParams {
  answer: string
  source: string
  useConsistency: boolean
  samples: number
}

interface Handlers {
  onProgress?: (p: { index: number; total: number; claim: string }) => void
  onFinal?: (report: Report) => void
  onError?: (message: string) => void
}

export async function detectStream(params: DetectParams, handlers: Handlers): Promise<void> {
  const qs = new URLSearchParams({
    answer: params.answer,
    source: params.source,
    use_consistency: String(params.useConsistency),
    samples: String(params.samples),
  })

  const resp = await fetch(`/api/stream?${qs.toString()}`)
  if (!resp.ok || !resp.body) {
    handlers.onError?.(`El servidor respondió con ${resp.status}`)
    return
  }

  const reader = resp.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ""

  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    // Los mensajes SSE se separan por una línea en blanco.
    const chunks = buffer.split("\n\n")
    buffer = chunks.pop() ?? ""
    for (const chunk of chunks) {
      const event = parseSse(chunk)
      if (!event) continue
      if (event.type === "progress") handlers.onProgress?.(event.data)
      else if (event.type === "final") handlers.onFinal?.(event.data as Report)
      else if (event.type === "error") handlers.onError?.(event.data.message ?? "Error desconocido")
    }
  }
}

function parseSse(chunk: string): { type: string; data: any } | null {
  let type = "message"
  const dataLines: string[] = []
  for (const line of chunk.split("\n")) {
    if (line.startsWith("event:")) type = line.slice(6).trim()
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim())
  }
  if (dataLines.length === 0) return null
  try {
    return { type, data: JSON.parse(dataLines.join("\n")) }
  } catch {
    return null
  }
}
