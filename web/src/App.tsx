import { useCallback, useEffect, useMemo, useState } from 'react'
import { API, useRun } from './useRun'
import { reduce } from './types'
import ServiceMap from './components/ServiceMap'
import Hypotheses from './components/Hypotheses'
import Verdict from './components/Verdict'
import Timeline from './components/Timeline'
import Scoreboard from './components/Scoreboard'
import Postmortem from './components/Postmortem'
import Guard from './components/Guard'
import JudgePanel from './components/JudgePanel'
import ProbeChip from './components/ProbeChip'
import Grouping from './components/Grouping'
import ChangeFeed from './components/ChangeFeed'
import IncidentClock from './components/IncidentClock'
import { useChanges, useLiveTopology } from './live'

export default function App() {
  const run = useRun()
  const v = useMemo(() => reduce(run.events), [run.events])
  const [mode, setMode] = useState('replay')
  const [name, setName] = useState('F08')
  const [ai, setAi] = useState(true)
  const [names, setNames] = useState<string[]>(['F08'])
  const [clock, setClock] = useState(0)
  const [tab, setTab] = useState<'room' | 'guard' | 'score' | 'post'>('room')
  useEffect(() => { fetch(`${API}/fixtures`).then(r => r.json()).then(n => n.length && mode === 'fixture' && setNames(n)).catch(() => {}) }, [mode])
  useEffect(() => { if (run.status !== 'running' || !run.t0) return; const i = setInterval(() => setClock(Date.now() - run.t0!), 200); return () => clearInterval(i) }, [run.status, run.t0])
  const live = useLiveTopology()
  const changes = useChanges()
  const showLive = run.status === 'idle' && !!live
  const mapNodes = showLive ? live!.nodes : v.nodes
  const mapEdges = showLive ? live!.edges : v.edges
  const startedAt = run.t0 ? new Date(run.t0).toISOString().slice(11, 19) : null
  const cause = v.hyps.find(h => h.id === v.verdict?.cause)
  const { attach } = run
  const onAutoRun = useCallback((id: string) => { setTab('room'); setMode('live'); setName('live'); attach(id) }, [attach])
  const secs = ((run.tCause ?? clock) / 1000).toFixed(1)
  const sel = 'rounded-lg border border-line bg-panel px-3 py-1.5 text-sm outline-none'
  return (
    <div className="grid h-full grid-rows-[auto_1fr] gap-3 p-4">
      <header className="flex items-center gap-3">
        <div className="text-xl font-extrabold tracking-tight">Trace<span className="text-bad">Proof</span></div>
        <nav className="ml-4 flex gap-1 text-sm">
          {([['room', 'Incident Room'], ['guard', 'Guard'], ['score', 'Scoreboard'], ['post', 'Postmortem']] as const).map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={`rounded-lg px-3 py-1.5 ${tab === k ? 'bg-panel text-ink' : 'text-mute hover:text-ink'}`}>{l}</button>)}
        </nav>
        <div className="flex-1" />
        <ProbeChip onAutoRun={onAutoRun} />
        <select className={sel} value={mode} onChange={e => { setMode(e.target.value); setName(e.target.value === 'live' ? 'live' : e.target.value === 'replay' ? 'F08' : names[0]) }}>
          <option value="replay">Replay recording</option><option value="fixture">Saved fault</option><option value="live">Live cluster</option>
        </select>
        {mode === 'fixture' && <select className={sel} value={name} onChange={e => setName(e.target.value)}>{names.map(n => <option key={n}>{n}</option>)}</select>}
        <label className="flex items-center gap-1.5 text-sm text-mute"><input type="checkbox" checked={ai} onChange={e => setAi(e.target.checked)} />Gemini</label>
        <button onClick={() => run.start(mode, name, ai)} disabled={run.status === 'running'} className="rounded-lg bg-bad px-5 py-2 text-sm font-bold text-white hover:brightness-110 disabled:opacity-50">{run.status === 'running' ? 'Investigating…' : 'Investigate'}</button>
        <div className="mono ml-2 text-right text-xs leading-tight text-mute">
          <div className="text-base text-ink">{secs}s {run.tCause ? 'to cause' : ''}</div>
          <div>{v.usage ? `${v.usage.tokens_in + v.usage.tokens_out} tokens` : '— tokens'} · {v.redacted} redacted</div>
        </div>
      </header>
      {tab === 'guard' ? <main className="min-h-0 overflow-y-auto"><Guard /></main> : tab === 'score' ? <main className="min-h-0 overflow-y-auto"><Scoreboard /></main> : tab === 'post' ? <main className="min-h-0 overflow-y-auto"><Postmortem runId={run.runId} ready={!!v.verdict} /></main> :
      <main className="grid min-h-0 grid-cols-[1.25fr_1fr] gap-4">
        <section className="grid min-h-0 grid-rows-[1fr_230px] gap-3">
          <div className="relative min-h-0 overflow-hidden rounded-2xl border border-line bg-panel">
            <ServiceMap nodes={mapNodes} edges={mapEdges} />
            <div className="absolute left-3 top-3 flex items-center gap-2">
              {showLive
                ? <span className="mono flex items-center gap-1.5 rounded-md border border-ok/50 bg-bg/80 px-2 py-0.5 text-[11px] text-ok"><span className="h-2 w-2 animate-pulse rounded-full bg-ok" />LIVE · {live?.ts}</span>
                : <span className="mono rounded-md border border-info/50 bg-bg/80 px-2 py-0.5 text-[11px] text-info">INVESTIGATION VIEW</span>}
              {!showLive && run.status !== 'running' && <button onClick={run.clear} className="rounded-md border border-line bg-bg/80 px-2 py-0.5 text-[11px] text-mute hover:text-ink">back to live map</button>}
            </div>
          </div>
          <Timeline changes={v.changes} k8s={v.k8s} alerts={v.alerts} />
        </section>
        <section className="min-h-0 space-y-3 overflow-y-auto pr-1">
          <JudgePanel busy={run.status === 'running'} traceproofSecs={run.tCause != null ? run.tCause / 1000 : null} onInvestigate={() => { setMode('live'); setName('live'); run.start('live', 'live', ai) }} />
          {v.reveal && <div className={`rounded-xl border-2 px-4 py-3 text-sm ${v.reveal.match ? 'border-ok bg-ok/10' : 'border-bad bg-bad/10'}`}><b>{v.reveal.match ? '✔ REVEAL: correct.' : '✖ REVEAL: missed.'}</b> The injected fault was <span className="mono">{v.reveal.fault}</span> on <b>{v.reveal.expected}</b>; TraceProof named <b>{v.reveal.named ?? 'nothing'}</b>.</div>}
          {v.proof && <div className={`rounded-xl border-2 px-4 py-3 text-sm ${v.proof.proven ? 'border-ok bg-ok/10 text-ok' : 'border-warn bg-warn/10 text-warn'}`}><b>{v.proof.proven ? '✔ PROVEN BY THE FIX' : '⚠ NOT PROVEN'}</b> · {v.proof.text}</div>}
          {v.alerts[0] && <div className="rounded-xl border border-bad/50 bg-bad/10 px-4 py-2 text-sm"><b className="text-bad">ALERT</b> · {v.alerts[0].title} <span className="mono text-mute">({v.alerts[0].service})</span></div>}
          <ChangeFeed changes={changes} />
          <IncidentClock v={v} changes={changes} startedAt={startedAt} live={mode === 'live'} />
          <Grouping g={v.grouping} />
          <Verdict verdict={v.verdict} cause={cause} fix={v.fix} decision={v.decision} onDecide={run.approve} />
          <div className="text-[11px] font-bold tracking-widest text-mute">HYPOTHESES · Gemini proposes, code decides</div>
          <Hypotheses hyps={v.hyps} />
          <div className="mono space-y-0.5 text-[11px] text-mute">{v.stages.map((s, i) => <div key={i}>{s.ts} · {s.name}: {s.text}</div>)}</div>
        </section>
      </main>}
    </div>
  )
}
