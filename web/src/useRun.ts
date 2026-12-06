import { useCallback, useEffect, useRef, useState } from 'react'
import type { Ev } from './types'

export const API = (import.meta as any).env?.VITE_API ?? 'http://localhost:8000'
export type Status = 'idle' | 'running' | 'done'

export function useRun() {
  const [events, setEvents] = useState<Ev[]>([])
  const [status, setStatus] = useState<Status>('idle')
  const [runId, setRunId] = useState<string | null>(null)
  const [t0, setT0] = useState<number | null>(null)
  const [tCause, setTCause] = useState<number | null>(null)
  const es = useRef<EventSource | null>(null)

  // Follow a run by id: used for runs we start and for runs the shop probe starts by itself.
  const attach = useCallback((id: string) => {
    es.current?.close()
    setEvents([]); setTCause(null); setStatus('running'); const t = Date.now(); setT0(t)
    setRunId(id)
    const s = new EventSource(`${API}/stream/${id}`); es.current = s
    s.onmessage = m => { const e = JSON.parse(m.data); setEvents(p => [...p, e]); if (e.type === 'verdict') setTCause(Date.now() - t) }
    s.addEventListener('end', () => { setStatus('done'); s.close() })
    s.onerror = () => { setStatus('done'); s.close() }
  }, [])

  const start = useCallback(async (mode: string, name: string, ai: boolean) => {
    setEvents([]); setStatus('running')
    const { id } = await fetch(`${API}/investigate`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ mode, name, ai }) }).then(r => r.json())
    attach(id)
  }, [attach])

  const approve = useCallback(async (decision: 'approved' | 'rejected') => {
    if (!runId) return
    // keep the stream open: the server appends fix_decision and a fresh topology
    await fetch(`${API}/approve/${runId}`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ fix: 'f1', decision }) })
    {
      es.current?.close()
      const s = new EventSource(`${API}/stream/${runId}`); es.current = s
      const seen = events.length; let n = 0
      s.onmessage = m => { n++; if (n > seen) setEvents(p => [...p, JSON.parse(m.data)]) }
      s.addEventListener('end', () => s.close())
    }
  }, [runId, events.length])

  useEffect(() => () => es.current?.close(), [])
  const clear = useCallback(() => { es.current?.close(); setEvents([]); setStatus('idle'); setRunId(null); setTCause(null); setT0(null) }, [])
  return { events, status, start, attach, approve, clear, t0, tCause, runId }
}
