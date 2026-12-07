import type { Ev, View } from '../types'
import { hhmmss, secs } from '../live'
import { Panel } from './ui'

// The incident as a sequence: when each stage happened, in seconds after the first one.
export default function IncidentClock({ v, changes, startedAt, live }: { v: View; changes: Ev[]; startedAt: string | null; live: boolean }) {
  // Only for live incidents: saved faults happened at another time, so mixing their times with "now" would mislead.
  if (!live || (!v.verdict && !v.alerts.length)) return null
  const svc = v.verdict?.service ?? v.marks?.service
  const changedAt = secs(v.marks?.changed_at)
  const flagged = [...changes].reverse().find(c => c.service === svc && c.risk === 'danger' && (changedAt == null || Math.abs((secs(c.ts) ?? 0) - changedAt) < 120))
  const approved = v.decision?.decision === 'approved' ? v.decision : undefined
  const stages: [string, string | null | undefined, string][] = [
    ['Bad change', v.marks?.changed_at, 'from change history'],
    ['Flagged', flagged?.ts, 'by the change watcher'],
    ['Customers hit', v.marks?.first_error, 'first error in logs'],
    ['Detected', v.alerts[0]?.ts ?? startedAt, v.alerts[0]?.source === 'synthetic probe' ? 'by the shop watch' : 'investigation started'],
    ['Cause found', v.verdict?.ts, 'confirmed by a check'],
    ['Fixed', approved?.ts, 'approved by a person'],
    ['Proven', v.proof?.proven ? v.proof.ts : null, 'errors stopped'],
  ]
  const base = stages.map(s => secs(s[1])).find(x => x != null) ?? null
  const flagBeforeHit = flagged && v.marks?.first_error && (secs(flagged.ts)! <= secs(v.marks.first_error)!)
  return (
    <Panel title="Incident timeline" aside="Seconds after the first stage, UTC">
      <ol className="grid grid-cols-7">
        {stages.map(([name, t, how], i) => {
          const s = secs(t)
          const done = s != null
          return (
            <li key={i} className="relative pr-2">
              <div className="flex items-center"><span className={`z-10 h-2.5 w-2.5 rounded-full ${done ? 'bg-info' : 'border border-line bg-bg'}`} />{i < stages.length - 1 && <span className={`h-px flex-1 ${done ? 'bg-info/50' : 'bg-line'}`} />}</div>
              <div className={`mt-2 text-xs font-medium ${done ? 'text-ink' : 'text-mute'}`}>{name}</div>
              <div className="mono text-sm tabular-nums">{done && base != null ? `+${(s - base + 86400) % 86400}s` : '—'}</div>
              <div className="text-[11px] leading-tight text-mute">{hhmmss(t) || how}</div>
            </li>
          )
        })}
      </ol>
      {flagBeforeHit && <p className="mt-3 text-sm text-ok">The watcher flagged the bad change before any customer saw an error.</p>}
    </Panel>
  )
}
