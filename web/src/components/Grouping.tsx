import { useState } from 'react'
import type { Ev } from '../types'

// "Many error signals, one cause": the alert storm an on-call engineer sees, sorted by TraceProof.
export default function Grouping({ g }: { g?: Ev }) {
  const [open, setOpen] = useState(false)
  if (!g || !g.signals) return null
  const role: Record<string, string> = { cause: 'text-bad', symptom: 'text-warn', unrelated: 'text-mute' }
  return (
    <div className="rounded-xl border border-line bg-panel p-3">
      <button className="flex w-full items-center gap-3 text-left" onClick={() => setOpen(!open)}>
        <span className="text-2xl font-extrabold">{g.signals}</span>
        <span className="text-sm">error signals from <b>{g.services}</b> services <span className="text-mute">→</span> <b className="text-bad">1 root cause{g.cause ? ` (${g.cause})` : ''}</b>
          <span className="block text-xs text-mute">{g.symptom_services.length ? `${g.symptom_services.join(', ')} only suffer because they call it` : 'no other service affected'}{g.unrelated_services.length ? ` · not related: ${g.unrelated_services.join(', ')}` : ''}</span></span>
        <span className="ml-auto text-xs text-mute">{open ? 'hide' : 'show all'}</span>
      </button>
      {open && <ul className="mono mt-2 max-h-48 space-y-0.5 overflow-y-auto text-[11px]">{g.items.map((s: any, i: number) => <li key={i}><span className={role[s.role]}>{s.role.padEnd(9)}</span> {s.service} · {s.kind}: {s.text}</li>)}</ul>}
    </div>
  )
}
