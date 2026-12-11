import { useEffect, useState } from 'react'
import { API } from './useRun'
import type { Edge, Ev, Node } from './types'

// The shop's health right now (every ~5 s), independent of any investigation.
export function useLiveTopology() {
  const [t, setT] = useState<{ nodes: Node[]; edges: Edge[]; ts?: string; error?: string } | null>(null)
  useEffect(() => {
    const s = new EventSource(`${API}/topology/stream`)
    s.onmessage = m => setT(JSON.parse(m.data))
    return () => s.close()
  }, [])
  return t
}

// Every change the watcher sees, newest last, each already judged by Guard.
export function useChanges() {
  const [list, setList] = useState<Ev[]>([])
  useEffect(() => {
    const s = new EventSource(`${API}/changes/stream`)
    s.onmessage = m => setList(p => [...p, JSON.parse(m.data)].slice(-50))
    return () => s.close()
  }, [])
  return list
}

// "HH:MM:SS" or ISO time -> seconds since midnight UTC
export function secs(t?: string | null): number | null {
  if (!t) return null
  const m = t.match(/(\d{2}):(\d{2}):(\d{2})/)
  return m ? +m[1] * 3600 + +m[2] * 60 + +m[3] : null
}
export const hhmmss = (t?: string | null) => t?.match(/\d{2}:\d{2}:\d{2}/)?.[0] ?? ''
