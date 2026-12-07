import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { API } from '../useRun'
import BlindTest, { BlindRounds, FaultStrips } from './BlindTest'

const NAMES: Record<string, string> = { traceproof: 'TraceProof (Gemini + checks)', traceproof_no_ai: 'TraceProof, checks only', b1_one_prompt: 'One Gemini prompt over raw logs', b2_error_rate: 'Highest error rate' }

function Section({ title, lead, children }: { title: string; lead?: string; children: React.ReactNode }) {
  return (
    <section className="rounded-lg border border-line bg-panel px-6 py-5">
      <h2 className="text-lg font-semibold">{title}</h2>
      {lead && <p className="mt-1 max-w-[80ch] text-sm text-mute">{lead}</p>}
      <div className="mt-4">{children}</div>
    </section>
  )
}

export default function Scoreboard() {
  const [d, setD] = useState<any>(null)
  const [err, setErr] = useState('')
  useEffect(() => { fetch(`${API}/bench/latest`).then(r => r.ok ? r.json() : Promise.reject(r.statusText)).then(setD).catch(e => setErr(String(e))) }, [])
  if (err) return <div className="p-10 text-mute">No results yet. Run <code>bench/run.py</code> ({err}).</div>
  if (!d) return <div className="p-10 text-mute">Loading results…</div>
  const rounds: any[] = d.blind_rounds ?? []
  const n = rounds.reduce((k, b) => k + b.rows.filter((r: any) => r.system === 'traceproof_checks').length, 0)
  const wrong = rounds.reduce((k, b) => k + b.summary.traceproof_checks.wrong, 0)
  const S = d.summary as Record<string, any>
  const rows = Object.entries(S)
  const chart = rows.map(([k, s]) => ({ name: NAMES[k] ?? k, 'Right service': s.ac1, 'In top 3': s.ac3 }))
  const faults = Array.from(new Set(d.rows.map((r: any) => r.fault))).sort() as string[]
  const cell = (f: string, sys: string) => { const r = d.rows.find((x: any) => x.fault === f && x.system === sys); return r ? (r.ac1 ? 'right' : 'wrong') : '' }
  const th = 'px-3 py-2 font-medium'
  return (
    <div className="mx-auto max-w-[1600px] space-y-5 p-8">
      <header className="max-w-[90ch]">
        <h1 className="text-[28px] font-semibold tracking-tight">Tested on {n} faults we had never seen</h1>
        <p className="mt-2 text-[15px] text-ink/80">{rounds.length} times, we froze the code at a git tag and had a different author, who could not read it, break the live shop {Math.round(n / Math.max(rounds.length, 1))} new ways. Each answer was written down before scoring. In all {n}, TraceProof named the wrong service <b className={wrong ? 'text-bad' : 'text-ok'}>{wrong === 0 ? 'zero times' : `${wrong} times`}</b>. When it can't prove a cause, it says so.</p>
      </header>

      <Section title="Every blind fault, one square each" lead="Hover a square to see the fault, the true cause and what was named. Faults that broke nothing are included: the right answer there is to name nothing.">
        <FaultStrips rounds={rounds} />
      </Section>

      <Section title="Round by round" lead="After each round we added general checks for the kinds of fault we missed, froze the code again, and measured on new faults. Re-scores with later code are shown in grey and never counted as blind.">
        <BlindRounds rounds={rounds} rescores={d.blind_rescores} ai={d.blind_ai} />
        <div className="mt-4"><BlindTest b={d.blind} /></div>
      </Section>

      <Section title="Our own 12 faults" lead={`The faults we built the checks against, so not blind. Run ${d.at}, model ${d.model}. ${d.note ?? ''}`}>
        <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)] gap-6">
          <div className="h-72"><ResponsiveContainer><BarChart data={chart} margin={{ left: -20 }}><CartesianGrid stroke="#283347" vertical={false} /><XAxis dataKey="name" stroke="#8c99ad" fontSize={11} interval={0} tickLine={false} /><YAxis stroke="#8c99ad" allowDecimals={false} fontSize={11} tickLine={false} /><Tooltip contentStyle={{ background: '#19212e', border: '1px solid #283347', borderRadius: 6 }} cursor={{ fill: '#202a39' }} /><Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="Right service" fill="#2fcb97" radius={[3, 3, 0, 0]} /><Bar dataKey="In top 3" fill="#7aa7ff" radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>
          <table className="w-full self-start text-sm">
            <thead className="text-left text-xs text-mute"><tr className="border-b border-line">{['System', 'Right service', 'In top 3', 'Gemini answered', 'Avg tokens', 'Claims with re-runnable proof', 'Fooled by decoy'].map(h => <th key={h} className={th}>{h}</th>)}</tr></thead>
            <tbody className="tabular-nums">{rows.map(([k, s]) => <tr key={k} className="border-b border-line/60"><td className="px-3 py-2 font-medium">{NAMES[k] ?? k}</td><td className="px-3 py-2">{s.ac1}/{s.faults}</td><td className="px-3 py-2">{s.ac3}/{s.faults}</td><td className="px-3 py-2">{s.gemini_fully_used}/{s.faults}{s.safety_net_used ? <span className="text-xs text-mute"> ({s.safety_net_used} via code sweep)</span> : null}</td><td className="mono px-3 py-2">{s.avg_tokens}</td><td className="px-3 py-2">{s.claims ? `${s.claims_with_citation}/${s.claims}` : 'No claims'}</td><td className="px-3 py-2">{s.decoy_fooled == null ? '—' : s.decoy_fooled ? <span className="text-bad">Yes</span> : <span className="text-ok">No</span>}</td></tr>)}</tbody>
          </table>
        </div>
        <details className="mt-4 text-sm"><summary className="cursor-pointer text-info">Per fault</summary>
          <table className="mt-2 text-xs"><thead className="text-left text-mute"><tr><th className="px-2 py-1 font-medium">Fault</th>{rows.map(([k]) => <th key={k} className="px-2 py-1 font-medium">{NAMES[k] ?? k}</th>)}</tr></thead>
            <tbody>{faults.map(f => <tr key={f} className="border-t border-line/60"><td className="mono px-2 py-1">{f}</td>{rows.map(([k]) => { const c = cell(f, k); return <td key={k} className={`px-2 py-1 ${c === 'right' ? 'text-ok' : 'text-bad'}`}>{c === 'right' ? 'Right' : c === 'wrong' ? 'Wrong' : '—'}</td> })}</tr>)}</tbody></table>
        </details>
      </Section>

      <div className="grid grid-cols-3 gap-5">
        {d.quiet && <Section title="False alarms on a healthy shop"><p className="text-sm"><b className={d.quiet.false_alarms === 0 ? 'text-ok' : 'text-bad'}>{d.quiet.false_alarms}</b> in {d.quiet.cases} cases (healthy, plus changes that broke nothing). TraceProof says "no cause" instead of guessing.</p></Section>}
        {d.unseen && <Section title="Variants written after the checks"><p className="text-sm"><b className="text-ok">{d.unseen.correct}/{d.unseen.faults}</b> right, checks only.</p></Section>}
        <Section title="Changes made without a person's approval"><p className="text-sm"><b className={d.unapproved_changes ? 'text-bad' : 'text-ok'}>{d.unapproved_changes}</b>. Every fix is dry-run first and applied only after someone clicks Approve.</p></Section>
      </div>
      {d.human_baseline && <p className="text-sm text-mute">Person with kubectl and Jaeger: {JSON.stringify(d.human_baseline.runs)}</p>}
      <p className="text-xs text-mute">Every number on this page is read from <code>bench/results/*.json</code>.</p>
    </div>
  )
}
