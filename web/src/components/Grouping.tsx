import { useState } from 'react'
import type { Ev } from '../types'
import { btn } from './ui'

// "Many error signals, one cause": the alert storm an on-call engineer sees, sorted by TraceProof.
export default function Grouping({ g }: { g?: Ev }) {
  const [open, setOpen] = useState(false)
  if (!g || !g.signals) return null
  const role: Record<string, string> = { cause: 'text-bad', symptom: 'text-warn', unrelated: 'text-mute' }
  return (
    <section className="rounded-lg border border-line bg-panel px-4 py-3">
      <div className="flex items-center gap-4">
        <div className="text-center"><div className="text-3xl font-semibold tabular-nums leading-none">{g.signals}</div><div className="mt-1 text-[11px] text-mute">error signals</div></div>
        <svg width="28" height="12" viewBox="0 0 28 12" className="text-mute" aria-hidden><path d="M1 6h24M20 1l5 5-5 5" fill="none" stroke="currentColor" strokeWidth="1.5" /></svg>
        <div className="flex-1 text-sm">
          <div>One root cause{g.cause ? <>: <b className="text-bad">{g.cause}</b></> : null}, across {g.services} services</div>
          <div className="text-xs text-mute">{g.symptom_services.length ? `${g.symptom_services.join(', ')} only suffer because they call it.` : 'No other service is affected.'}{g.unrelated_services.length ? ` Not related: ${g.unrelated_services.join(', ')}.` : ''}</div>
        </div>
        <button className={btn.quiet} onClick={() => setOpen(!open)} aria-expanded={open}>{open ? 'Hide signals' : 'Show signals'}</button>
      </div>
      {open && <ul className="mono mt-3 max-h-48 space-y-0.5 overflow-y-auto border-t border-line pt-2 text-xs">{g.items.map((s: any, i: number) => <li key={i}><span className={`inline-block w-20 ${role[s.role]}`}>{s.role}</span>{s.service}, {s.kind}: {s.text}</li>)}</ul>}
    </section>
  )
}
