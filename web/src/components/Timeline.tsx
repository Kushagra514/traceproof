import { useEffect, useRef } from 'react'
import { Timeline as VisTimeline } from 'vis-timeline/standalone'
import { DataSet } from 'vis-data'
import 'vis-timeline/styles/vis-timeline-graph2d.css'
import type { Ev } from '../types'

const day = new Date().toISOString().slice(0, 10)
const at = (ts: string) => new Date(`${day}T${ts}Z`)

// Small wrapper: swimlane per service; changes (orange), errors (red), k8s events (green).
export default function Timeline({ changes, k8s, alerts }: { changes: Ev[]; k8s: Ev[]; alerts: Ev[] }) {
  const el = useRef<HTMLDivElement>(null)
  const tl = useRef<VisTimeline | null>(null)
  const items = useRef(new DataSet<any>([]))
  const groups = useRef(new DataSet<any>([]))

  useEffect(() => {
    tl.current = new VisTimeline(el.current!, items.current, groups.current, { height: '100%', stack: true, zoomable: true, orientation: 'top', margin: { item: 4 } })
    return () => tl.current?.destroy()
  }, [])

  useEffect(() => {
    const list: any[] = []; const gs = new Set<string>()
    changes.forEach((c, i) => { gs.add(c.service); list.push({ id: `c${i}`, group: c.service, start: at(c.ts!), content: `⚙ ${c.what}`, className: 'change', type: 'box' }) })
    k8s.forEach((k, i) => { const s = String(k.object).split('/')[1]?.replace(/-[a-z0-9]+(-[a-z0-9]+)?$/, '') ?? 'cluster'; gs.add(s); list.push({ id: `k${i}`, group: s, start: at(k.ts!), content: k.reason, className: 'k8s', type: 'point' }) })
    alerts.forEach((a, i) => { gs.add(a.service); list.push({ id: `a${i}`, group: a.service, start: at(a.ts!), content: `🔥 ${a.title}`, className: 'error', type: 'box' }) })
    groups.current.clear(); groups.current.add([...gs].sort().map(g => ({ id: g, content: g })))
    items.current.clear(); items.current.add(list)
    if (list.length) tl.current?.fit({ animation: false })
  }, [changes, k8s, alerts])

  return <div ref={el} className="h-full w-full" />
}
