import type { Ev, View } from '../types'
import { hhmmss, secs } from '../live'

// The incident in stages, with the time each one happened and how long after the change it was.
export default function IncidentClock({ v, changes, startedAt, live }: { v: View; changes: Ev[]; startedAt: string | null; live: boolean }) {
  // Only for live incidents: saved faults happened at another time, so mixing their times with "now" would mislead.
  if (!live || (!v.verdict && !v.alerts.length)) return null
  const svc = v.verdict?.service ?? v.marks?.service
  const changedAt = secs(v.marks?.changed_at)
  const flagged = [...changes].reverse().find(c => c.service === svc && c.risk === 'danger' && (changedAt == null || Math.abs((secs(c.ts) ?? 0) - changedAt) < 120))
  const approved = v.decision?.decision === 'approved' ? v.decision : undefined
  const stages: [string, string | null | undefined, string][] = [
    ['Bad change', v.marks?.changed_at, 'from the change history'],
    ['Flagged by watcher', flagged?.ts, 'Guard on the live change'],
    ['Customers hit', v.marks?.first_error, 'first error in the logs'],
    ['Detected', v.alerts[0]?.ts ?? startedAt, v.alerts[0]?.source === 'synthetic probe' ? 'shop probe, by itself' : 'investigation started'],
    ['Cause found', v.verdict?.ts, 'confirmed by a check'],
    ['Fixed', approved?.ts, 'human approved'],
    ['Proven', v.proof?.proven ? v.proof.ts : null, 'errors stopped'],
  ]
  const base = stages.map(s => secs(s[1])).find(x => x != null) ?? null
  const flagBeforeHit = flagged && v.marks?.first_error && (secs(flagged.ts)! <= secs(v.marks.first_error)!)
  return (
    <div className="rounded-xl border border-line bg-panel p-3">
      <div className="mb-2 text-[11px] font-bold tracking-widest text-mute">INCIDENT CLOCK (UTC)</div>
      <div className="grid grid-cols-7 gap-1">
        {stages.map(([name, t, how], i) => {
          const s = secs(t)
          return (
            <div key={i} className={`rounded-lg border px-1.5 py-1.5 text-center ${s != null ? 'border-info/50 bg-info/5' : 'border-line opacity-40'}`}>
              <div className="text-[10px] font-bold leading-tight">{name}</div>
              <div className="mono text-sm">{s != null && base != null ? `+${(s - base + 86400) % 86400}s` : '—'}</div>
              <div className="mono text-[9px] text-mute">{hhmmss(t) || how}</div>
            </div>
          )
        })}
      </div>
      {flagBeforeHit && <div className="mt-2 text-xs text-ok">✔ The watcher flagged the bad change before any customer saw an error.</div>}
    </div>
  )
}
