import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { API } from '../useRun'
import BlindTest, { BlindRounds } from './BlindTest'

const NAMES: Record<string, string> = { traceproof: 'TraceProof (Gemini + checks)', traceproof_no_ai: 'TraceProof checks only', b1_one_prompt: 'B1 one Gemini prompt', b2_error_rate: 'B2 highest error rate' }

export default function Scoreboard() {
  const [d, setD] = useState<any>(null)
  const [err, setErr] = useState('')
  useEffect(() => { fetch(`${API}/bench/latest`).then(r => r.ok ? r.json() : Promise.reject(r.statusText)).then(setD).catch(e => setErr(String(e))) }, [])
  if (err) return <div className="p-8 text-mute">No results yet. Run <code>bench/run.py</code>. ({err})</div>
  if (!d) return <div className="p-8 text-mute">Loading…</div>
  const S = d.summary as Record<string, any>
  const rows = Object.entries(S)
  const chart = rows.map(([k, s]) => ({ name: NAMES[k] ?? k, 'Right service (top 1)': s.ac1, 'In top 3': s.ac3, faults: s.faults }))
  const faults = Array.from(new Set(d.rows.map((r: any) => r.fault))).sort() as string[]
  const cell = (f: string, sys: string) => { const r = d.rows.find((x: any) => x.fault === f && x.system === sys); return r ? (r.ac1 ? '✓' : '✗') : '–' }
  return (
    <div className="space-y-5 overflow-y-auto p-2">
      <BlindRounds rounds={d.blind_rounds} rescores={d.blind_rescores} ai={d.blind_ai} />
      <BlindTest b={d.blind} />
      <div className="text-sm text-mute">Every number comes from <code>bench/results/latest.json</code> (run {d.at}, model {d.model}). {d.note}</div>
      <div className="h-72 rounded-2xl border border-line bg-panel p-4">
        <ResponsiveContainer><BarChart data={chart}><CartesianGrid stroke="#1e2a3d" /><XAxis dataKey="name" stroke="#8394ad" fontSize={12} /><YAxis stroke="#8394ad" allowDecimals={false} /><Tooltip contentStyle={{ background: '#111826', border: '1px solid #1e2a3d' }} /><Legend />
          <Bar dataKey="Right service (top 1)" fill="#34d399" /><Bar dataKey="In top 3" fill="#60a5fa" /></BarChart></ResponsiveContainer>
      </div>
      <table className="w-full rounded-2xl border border-line bg-panel text-sm">
        <thead className="text-left text-mute"><tr>{['System', 'Faults', 'Right (top 1)', 'In top 3', 'Gemini answered', 'Avg tokens', 'Avg cost', 'Claims with re-runnable proof', 'Decoy fooled?'].map(h => <th key={h} className="p-3">{h}</th>)}</tr></thead>
        <tbody>{rows.map(([k, s]) => <tr key={k} className="border-t border-line"><td className="p-3 font-semibold">{NAMES[k] ?? k}</td><td className="p-3">{s.faults}</td><td className="p-3">{s.ac1}/{s.faults}</td><td className="p-3">{s.ac3}/{s.faults}</td><td className="p-3">{s.gemini_fully_used}/{s.faults}{s.safety_net_used ? <span className="text-info"> ({s.safety_net_used} needed the code sweep)</span> : null}{s.errors ? <span className="text-warn"> ({s.errors} errors)</span> : null}</td><td className="p-3 mono">{s.avg_tokens}</td><td className="p-3 mono">{s.avg_usd == null ? 'not priced' : s.avg_inr != null ? `₹${s.avg_inr}` : `$${s.avg_usd}`}</td><td className="p-3">{s.claims ? `${s.claims_with_citation}/${s.claims}` : 'no claims made'}</td><td className="p-3">{s.decoy_fooled == null ? '–' : s.decoy_fooled ? 'yes' : 'no'}</td></tr>)}</tbody>
      </table>
      <div className="rounded-2xl border border-line bg-panel p-3"><div className="mb-2 text-[11px] font-bold tracking-widest text-mute">PER FAULT (top 1 correct?)</div>
        <table className="mono w-full text-xs"><thead className="text-left text-mute"><tr><th className="p-1">fault</th>{rows.map(([k]) => <th key={k} className="p-1">{k}</th>)}</tr></thead>
          <tbody>{faults.map(f => <tr key={f} className="border-t border-line"><td className="p-1">{f}</td>{rows.map(([k]) => <td key={k} className={`p-1 ${cell(f, k) === '✓' ? 'text-ok' : 'text-bad'}`}>{cell(f, k)}</td>)}</tr>)}</tbody></table></div>
      {d.unseen && <div className="rounded-2xl border border-line bg-panel p-3 text-sm"><b>Unseen faults</b> (written after the checks were frozen, checks only): <b className="text-ok">{d.unseen.correct}/{d.unseen.faults}</b> correct. Two of them (<span className="mono">{d.unseen.rows.filter((r: any) => r.no_effect).map((r: any) => r.fault).join(', ')}</span>) did not break anything; \"no cause\" is the right answer there.</div>}
      {d.quiet && <div className="rounded-2xl border border-line bg-panel p-3 text-sm"><b>False alarms</b> on shops where nothing is broken ({d.quiet.cases} cases: healthy, plus faults that changed nothing): <b className={d.quiet.false_alarms === 0 ? 'text-ok' : 'text-bad'}>{d.quiet.false_alarms}</b>. TraceProof says "no cause" instead of guessing.</div>}
      <div className="text-sm text-mute">Unapproved changes: <b className="text-ink">{d.unapproved_changes}</b> · Human baseline (B3): <b className="text-ink">{d.human_baseline ? JSON.stringify(d.human_baseline.runs) : 'not measured yet'}</b></div>
    </div>
  )
}
