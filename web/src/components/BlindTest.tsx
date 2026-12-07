// Blind test: faults written by someone who never saw the checks, after the code was frozen at a git tag.
const LABEL: Record<string, string> = { traceproof_ai: 'TraceProof (Gemini + checks)', traceproof_checks: 'TraceProof checks only', b2_error_rate: 'B2 highest error rate' }
const OUT: Record<string, [string, string]> = {
  correct: ['right', 'text-ok'], abstained: ['said "not sure"', 'text-warn'], wrong: ['wrong service', 'text-bad'], false_alarm: ['false alarm', 'text-bad'], risk_flagged: ['flagged as risk', 'text-info'],
}

// Every blind round side by side: measure, add checks for the gaps, freeze again, measure on NEW faults.
export function BlindRounds({ rounds, rescores, ai }: { rounds?: any[]; rescores?: any[]; ai?: any[] }) {
  if (!rounds || rounds.length < 2) return null
  const pick = (b: any) => b.summary.traceproof_ai ?? b.summary.traceproof_checks
  const real = (b: any) => b.rows.filter((r: any) => r.system === 'traceproof_checks' && r.truth).length
  const found = (b: any) => b.rows.filter((r: any) => r.system === 'traceproof_checks' && r.truth && r.outcome === 'correct').length
  return (
    <div className="rounded-2xl border border-line bg-panel p-4">
      <div className="mb-2 text-[11px] font-bold tracking-widest text-mute">BLIND ROUNDS · MEASURE → ADD CHECKS → FREEZE → MEASURE ON NEW FAULTS</div>
      <table className="w-full text-sm">
        <thead className="text-left text-mute"><tr><th className="p-2">Round</th><th className="p-2">Code frozen at</th><th className="p-2">Right overall</th><th className="p-2">Real faults found</th><th className="p-2">Not sure</th><th className="p-2">Wrong</th><th className="p-2">False alarms</th><th className="p-2">Flagged as risk</th></tr></thead>
        <tbody>{rounds.map(b => { const s = pick(b); return (
          <tr key={b.round} className="border-t border-line"><td className="p-2 font-semibold">Round {b.round} (blind)</td><td className="mono p-2 text-xs">{b.frozen_tag} · {b.frozen_commit}</td>
            <td className="p-2 text-ok">{s.correct}/{s.faults}</td><td className="p-2">{found(b)}/{real(b)}</td><td className="p-2 text-warn">{s.abstained}</td><td className={`p-2 ${s.wrong ? 'text-bad' : 'text-ok'}`}>{s.wrong}</td><td className={`p-2 ${s.false_alarm ? 'text-bad' : 'text-ok'}`}>{s.false_alarm}</td><td className="p-2 text-info">{s.risk_flagged ?? '—'}{s.outage_called_risk ? <span className="text-warn"> ({s.outage_called_risk} real outage called risk)</span> : null}</td></tr>) })}
          {(ai ?? []).map(b => { const s = b.summary.traceproof_ai; const named = b.rows.filter((r: any) => r.named).length; const byAi = b.rows.filter((r: any) => r.named && r.ai_ok && !r.safety_net).length; return (
            <tr key={'a' + b.round} className="border-t border-line"><td className="p-2">Round {b.round} with Gemini <span className="mono text-xs text-mute">({b.model})</span></td><td className="mono p-2 text-xs">{b.frozen_tag} · {b.frozen_commit}</td>
              <td className="p-2 text-ok">{s.correct}/{s.faults}</td><td className="p-2 text-xs text-mute">Gemini's own guess found {byAi}/{named}; code sweep the rest · ~{s.avg_tokens} tokens</td><td className="p-2 text-warn">{s.abstained}</td><td className={`p-2 ${s.wrong ? 'text-bad' : 'text-ok'}`}>{s.wrong}</td><td className={`p-2 ${s.false_alarm ? 'text-bad' : 'text-ok'}`}>{s.false_alarm}</td><td className="p-2 text-info">{s.risk_flagged ?? '—'}</td></tr>) })}
          {(rescores ?? []).map(b => { const s = pick(b); return (
            <tr key={'r' + b.round} className="border-t border-line text-mute"><td className="p-2">Round {b.round} re-scored with later code (not blind)</td><td className="p-2 text-xs">—</td><td className="p-2">{s.correct}/{s.faults}</td><td className="p-2" /><td className="p-2">{s.abstained}</td><td className="p-2">{s.wrong}</td><td className="p-2">{s.false_alarm}</td><td className="p-2">{s.risk_flagged ?? '—'}</td></tr>) })}</tbody>
      </table>
    </div>
  )
}

export default function BlindTest({ b }: { b: any }) {
  if (!b) return null
  const S = Object.entries(b.summary as Record<string, any>)
  const cats = Object.keys((S[0]?.[1] as any)?.by_category ?? {})
  const main = S.find(([k]) => k === 'traceproof_ai') ?? S[0]
  return (
    <div className="space-y-3 rounded-2xl border-2 border-info/50 bg-panel p-4">
      <div className="text-[11px] font-bold tracking-widest text-info">BLIND TEST · ROUND {b.round} · FAULTS WE NEVER SAW</div>
      <div className="text-sm text-mute">{b.note} Code frozen at <span className="mono text-ink">{b.frozen_tag}</span> (<span className="mono">{b.frozen_commit}</span>), scored {b.at}.</div>
      {main && <div className="text-sm">
        <b>{LABEL[main[0]] ?? main[0]}</b>: <b className="text-ok">{main[1].correct}/{main[1].faults} right</b>, <b className="text-warn">{main[1].abstained} said "not sure"</b>, <b className={main[1].wrong ? 'text-bad' : 'text-ok'}>{main[1].wrong} wrong</b>, <b className={main[1].false_alarm ? 'text-bad' : 'text-ok'}>{main[1].false_alarm} false alarms</b>{main[1].decoys ? <>, decoy fooled {main[1].decoy_fooled}/{main[1].decoys}</> : null}.
      </div>}
      <table className="w-full text-sm">
        <thead className="text-left text-mute"><tr><th className="p-2">System</th><th className="p-2">Right</th><th className="p-2">Not sure</th><th className="p-2">Wrong</th><th className="p-2">False alarm</th>{cats.map(c => <th key={c} className="p-2 text-xs">{c}</th>)}</tr></thead>
        <tbody>{S.map(([k, s]) => <tr key={k} className="border-t border-line">
          <td className="p-2 font-semibold">{LABEL[k] ?? k}</td><td className="p-2 text-ok">{s.correct}/{s.faults}</td><td className="p-2 text-warn">{s.abstained}</td><td className="p-2 text-bad">{s.wrong}</td><td className="p-2 text-bad">{s.false_alarm}</td>
          {cats.map(c => <td key={c} className="mono p-2 text-xs">{s.by_category[c] ? `${s.by_category[c].correct}/${s.by_category[c].faults}` : '–'}</td>)}
        </tr>)}</tbody>
      </table>
      <details className="text-xs"><summary className="cursor-pointer text-mute">every blind fault</summary>
        <table className="mono mt-2 w-full"><thead className="text-left text-mute"><tr><th className="p-1">fault</th><th className="p-1">category</th><th className="p-1">what broke</th><th className="p-1">truth</th>{S.map(([k]) => <th key={k} className="p-1">{k}</th>)}</tr></thead>
          <tbody>{Array.from(new Set(b.rows.map((r: any) => r.fault))).map((f: any) => { const rs = b.rows.filter((r: any) => r.fault === f); return (
            <tr key={f} className="border-t border-line"><td className="p-1">{f}</td><td className="p-1">{rs[0].category}</td><td className="p-1 font-sans">{rs[0].what}</td><td className="p-1">{rs[0].truth ?? 'nothing broke'}</td>
              {S.map(([k]) => { const r = rs.find((x: any) => x.system === k); const [t, c] = OUT[r?.outcome] ?? ['–', '']; return <td key={k} className={`p-1 ${c}`}>{r?.named ?? '—'} · {t}</td> })}</tr>) })}</tbody></table>
      </details>
    </div>
  )
}
