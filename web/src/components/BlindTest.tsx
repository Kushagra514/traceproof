// Blind test: faults written by someone who never saw the checks, after the code was frozen at a git tag.
import { useState } from 'react'
import { Pill } from './ui'

const OUT: Record<string, { word: string; cell: string }> = {
  correct: { word: 'Right', cell: 'bg-ok' },
  risk_flagged: { word: 'Named as a risk (nothing broke)', cell: 'bg-info' },
  abstained: { word: 'Said "not sure"', cell: 'border border-warn bg-warn/20' },
  wrong: { word: 'Wrong service', cell: 'bg-bad' },
  false_alarm: { word: 'False alarm', cell: 'border border-bad bg-bad/50' },
}
const SYS: Record<string, string> = { traceproof_checks: 'TraceProof', b2_error_rate: 'Highest error rate (typical dashboard)' }

/** One square per blind fault, grouped by round: the honest picture in one glance. */
export function FaultStrips({ rounds }: { rounds?: any[] }) {
  if (!rounds?.length) return null
  const total = (sys: string, o: string) => rounds.reduce((n, b) => n + b.rows.filter((r: any) => r.system === sys && r.outcome === o).length, 0)
  const faults = rounds.reduce((n, b) => n + b.rows.filter((r: any) => r.system === 'traceproof_checks').length, 0)
  return (
    <div className="space-y-5">
      {Object.entries(SYS).map(([sys, label]) => (
        <div key={sys}>
          <div className="mb-2 flex items-baseline gap-3">
            <h3 className="text-[15px] font-semibold">{label}</h3>
            <span className="text-sm text-mute"><b className="text-ok">{total(sys, 'correct')}</b> right, <b className="text-bad">{total(sys, 'wrong')}</b> wrong service, <b className="text-bad">{total(sys, 'false_alarm')}</b> false alarms{sys === 'traceproof_checks' && <>, <b className="text-warn">{total(sys, 'abstained')}</b> "not sure"</>}, out of {faults}</span>
          </div>
          <div className="flex gap-5">
            {rounds.map(b => (
              <div key={b.round}>
                <div className="grid grid-cols-12 gap-[3px]">
                  {b.rows.filter((r: any) => r.system === sys).map((r: any) => (
                    <span key={r.fault} title={`${r.fault}: ${r.what}\nTruth: ${r.truth ?? 'nothing broke'}. Named: ${r.named ?? 'nothing'} (${OUT[r.outcome]?.word})`} className={`h-4 w-4 rounded-[3px] ${OUT[r.outcome]?.cell ?? 'bg-line'}`} />
                  ))}
                </div>
                <div className="mt-1 text-xs text-mute">Round {b.round}</div>
              </div>
            ))}
          </div>
        </div>
      ))}
      <div className="flex flex-wrap gap-4 text-xs text-mute">{Object.values(OUT).map(o => <span key={o.word} className="flex items-center gap-1.5"><span className={`h-3 w-3 rounded-[3px] ${o.cell}`} />{o.word}</span>)}</div>
    </div>
  )
}

// Every blind round side by side: measure, add checks for the gaps, freeze again, measure on NEW faults.
export function BlindRounds({ rounds, rescores, ai }: { rounds?: any[]; rescores?: any[]; ai?: any[] }) {
  if (!rounds || rounds.length < 2) return null
  const real = (b: any) => b.rows.filter((r: any) => r.system === 'traceproof_checks' && r.truth).length
  const found = (b: any) => b.rows.filter((r: any) => r.system === 'traceproof_checks' && r.truth && r.outcome === 'correct').length
  const aiBy = Object.fromEntries((ai ?? []).map(b => [b.round, b]))
  const th = 'px-3 py-2 font-medium'
  return (
    <table className="w-full text-sm">
      <thead className="text-left text-xs text-mute"><tr className="border-b border-line"><th className={th}>Round</th><th className={th}>Code frozen at</th><th className={th + ' text-right'}>Right</th><th className={th + ' text-right'}>Real faults found</th><th className={th + ' text-right'}>Not sure</th><th className={th + ' text-right'}>Wrong service</th><th className={th + ' text-right'}>False alarms</th><th className={th + ' text-right'}>Named as risk</th><th className={th}>With Gemini on</th></tr></thead>
      <tbody className="tabular-nums">
        {rounds.map(b => { const s = b.summary.traceproof_checks; const a = aiBy[b.round]; const as = a?.summary.traceproof_ai; return (
          <tr key={b.round} className="border-b border-line/60">
            <td className="px-3 py-2.5 font-medium">Round {b.round}</td>
            <td className="mono px-3 py-2.5 text-xs text-mute">{b.frozen_tag} {b.frozen_commit}</td>
            <td className="px-3 py-2.5 text-right">{s.correct}/{s.faults}</td>
            <td className="px-3 py-2.5 text-right">{found(b)}/{real(b)} <span className="text-mute">({Math.round(100 * found(b) / real(b))}%)</span></td>
            <td className="px-3 py-2.5 text-right text-warn">{s.abstained}</td>
            <td className={`px-3 py-2.5 text-right font-semibold ${s.wrong ? 'text-bad' : 'text-ok'}`}>{s.wrong}</td>
            <td className={`px-3 py-2.5 text-right ${s.false_alarm ? 'text-bad' : 'text-ok'}`}>{s.false_alarm}</td>
            <td className="px-3 py-2.5 text-right text-info">{s.risk_flagged ?? '—'}{s.outage_called_risk ? <span className="text-warn"> ({s.outage_called_risk} outage{s.outage_called_risk > 1 ? 's' : ''} miscalled)</span> : null}</td>
            <td className="px-3 py-2.5 text-xs text-mute">{as ? <>{as.correct}/{as.faults} right, {as.wrong} wrong. Gemini's own guess found {a.rows.filter((r: any) => r.named && r.ai_ok && !r.safety_net).length} of {a.rows.filter((r: any) => r.named).length}</> : 'Not run yet (Gemini quota)'}</td>
          </tr>) })}
        {(rescores ?? []).map(b => { const s = b.summary.traceproof_checks; return (
          <tr key={'r' + b.round} className="border-b border-line/60 text-mute">
            <td className="px-3 py-2" colSpan={2}>Round {b.round} re-scored with later code (not blind)</td>
            <td className="px-3 py-2 text-right">{s.correct}/{s.faults}</td><td /><td className="px-3 py-2 text-right">{s.abstained}</td><td className="px-3 py-2 text-right">{s.wrong}</td><td className="px-3 py-2 text-right">{s.false_alarm}</td><td className="px-3 py-2 text-right">{s.risk_flagged ?? '—'}</td><td />
          </tr>) })}
      </tbody>
    </table>
  )
}

/** Every fault of one round, with what each system named. */
export default function BlindTest({ b }: { b: any }) {
  const [open, setOpen] = useState(false)
  if (!b) return null
  const S = Object.entries(b.summary as Record<string, any>)
  return (
    <div>
      <button className="text-sm text-info hover:underline" onClick={() => setOpen(!open)} aria-expanded={open}>{open ? 'Hide' : 'Show'} every fault in round {b.round}</button>
      {open && (
        <table className="mt-3 w-full text-sm">
          <thead className="text-left text-xs text-mute"><tr className="border-b border-line"><th className="px-2 py-2 font-medium">Fault</th><th className="px-2 py-2 font-medium">What broke</th><th className="px-2 py-2 font-medium">Truth</th>{S.map(([k]) => <th key={k} className="px-2 py-2 font-medium">{SYS[k] ?? k}</th>)}</tr></thead>
          <tbody>{Array.from(new Set(b.rows.map((r: any) => r.fault))).map((f: any) => { const rs = b.rows.filter((r: any) => r.fault === f); return (
            <tr key={f} className="border-b border-line/60 align-top">
              <td className="mono px-2 py-2 text-xs">{f}</td><td className="max-w-[60ch] px-2 py-2 text-ink/85">{rs[0].what}<div className="text-xs text-mute">{rs[0].category}</div></td><td className="px-2 py-2">{rs[0].truth ?? <span className="text-mute">nothing broke</span>}</td>
              {S.map(([k]) => { const r = rs.find((x: any) => x.system === k); const o = OUT[r?.outcome]; return <td key={k} className="px-2 py-2"><div>{r?.named ?? <span className="text-mute">nothing</span>}</div>{o && <Pill tone={r.outcome === 'correct' ? 'ok' : r.outcome === 'abstained' ? 'warn' : r.outcome === 'risk_flagged' ? 'info' : 'bad'} className="mt-0.5">{o.word}</Pill>}</td> })}
            </tr>) })}</tbody>
        </table>
      )}
    </div>
  )
}
