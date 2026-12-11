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
import { Panel, Pill, Dot, btn } from './components/ui'
import { useChanges, useLiveTopology } from './live'

type Tab = 'room' | 'guard' | 'score' | 'post'
const TABS: [Tab, string][] = [['room', 'Incident room'], ['guard', 'Change guard'], ['score', 'Blind test results'], ['post', 'Postmortem']]
const SOURCES: [string, string][] = [['replay', 'Recording'], ['fixture', 'Saved fault'], ['live', 'Live cluster']]

function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden>
        <rect x="0.5" y="0.5" width="25" height="25" rx="6" fill="#202a39" stroke="#283347" />
        <polyline points="4,17 9,17 11.5,9 14.5,20 17,13 22,13" fill="none" stroke="#e8edf5" strokeWidth="1.8" strokeLinejoin="round" strokeLinecap="round" />
        <circle cx="22" cy="13" r="2.4" fill="#f4d35e" />
      </svg>
      <span className="text-[17px] font-semibold tracking-tight">TraceProof</span>
    </div>
  )
}

export default function App() {
  const run = useRun()
  const v = useMemo(() => reduce(run.events), [run.events])
  const [mode, setMode] = useState('replay')
  const [name, setName] = useState('F08')
  const [ai, setAi] = useState(true)
  const [names, setNames] = useState<string[]>(['F08'])
  const [clock, setClock] = useState(0)
  const [tab, setTab] = useState<Tab>('room')
  const [showLog, setShowLog] = useState(false)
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
  const active = run.status !== 'idle' || !!v.verdict
  const tokens = v.usage ? v.usage.tokens_in + v.usage.tokens_out : null

  const tools = <>
    <JudgePanel busy={run.status === 'running'} traceproofSecs={run.tCause != null ? run.tCause / 1000 : null} onInvestigate={() => { setMode('live'); setName('live'); run.start('live', 'live', ai) }} />
    <ChangeFeed changes={changes} />
  </>

  return (
    <div className="grid h-full grid-rows-[auto_1fr]">
      <header className="flex items-center gap-6 border-b border-line bg-panel/60 px-5 py-3">
        <Logo />
        <nav className="flex gap-1" aria-label="Screens">
          {TABS.map(([k, l]) => <button key={k} onClick={() => setTab(k)} aria-current={tab === k} className={`rounded-md px-3 py-1.5 text-sm ${tab === k ? 'bg-raised font-medium text-ink' : 'text-mute hover:text-ink'}`}>{l}</button>)}
        </nav>
        <div className="flex-1" />
        <ProbeChip onAutoRun={onAutoRun} />
        {tab === 'room' && <>
          <div className="flex rounded-md border border-line p-0.5" role="radiogroup" aria-label="What to investigate">
            {SOURCES.map(([k, l]) => <button key={k} role="radio" aria-checked={mode === k} onClick={() => { setMode(k); setName(k === 'live' ? 'live' : k === 'replay' ? 'F08' : names[0]) }} className={`rounded px-3 py-1 text-sm ${mode === k ? 'bg-raised text-ink' : 'text-mute hover:text-ink'}`}>{l}</button>)}
          </div>
          {mode === 'fixture' && <select aria-label="Saved fault" className="rounded-md border border-line bg-panel px-2 py-1.5 text-sm" value={name} onChange={e => setName(e.target.value)}>{names.map(n => <option key={n}>{n}</option>)}</select>}
          <label className="flex cursor-pointer items-center gap-2 text-sm text-mute" title="Gemini suggests which checks to run and writes the summary. Code decides every result.">
            <span className={`relative h-5 w-9 rounded-full transition-colors ${ai ? 'bg-info' : 'bg-line'}`}><span className={`absolute top-0.5 h-4 w-4 rounded-full bg-ink transition-all ${ai ? 'left-[18px]' : 'left-0.5'}`} /></span>
            <input type="checkbox" className="sr-only" checked={ai} onChange={e => setAi(e.target.checked)} />Gemini
          </label>
          <button onClick={() => run.start(mode, name, ai)} disabled={run.status === 'running'} className={btn.primary}>{run.status === 'running' ? 'Investigating…' : 'Investigate'}</button>
          <div className="w-28 text-right leading-tight">
            <div className="mono text-lg tabular-nums">{secs}s</div>
            <div className="text-xs text-mute">{run.tCause ? 'to root cause' : run.status === 'running' ? 'elapsed' : 'ready'}</div>
          </div>
        </>}
      </header>

      {tab === 'guard' ? <main className="min-h-0 overflow-y-auto"><Guard /></main>
        : tab === 'score' ? <main className="min-h-0 overflow-y-auto"><Scoreboard /></main>
        : tab === 'post' ? <main className="min-h-0 overflow-y-auto"><Postmortem runId={run.runId} ready={!!v.verdict} /></main>
        : <main className="grid min-h-0 grid-cols-[minmax(0,1.3fr)_minmax(560px,1fr)] gap-4 p-4">
          <section className="grid min-h-0 grid-rows-[1fr_220px] gap-4">
            <div className="relative min-h-0 overflow-hidden rounded-lg border border-line bg-panel">
              <ServiceMap nodes={mapNodes} edges={mapEdges} />
              <div className="absolute left-4 top-3 flex items-center gap-2">
                <h2 className="h-section">Service map</h2>
                {showLive && live?.error ? <Pill tone="bad">{live.error}</Pill> : showLive ? <Pill tone="ok"><Dot tone="ok" pulse />Live, updated {live?.ts}</Pill> : mapNodes.length ? <Pill tone="info">As seen by this investigation</Pill> : null}
                {!showLive && run.status !== 'running' && mapNodes.length > 0 && <button onClick={run.clear} className={btn.quiet}>Back to live map</button>}
              </div>
              <div className="absolute bottom-3 left-4 flex gap-4 text-xs text-mute">
                <span className="flex items-center gap-1.5"><Dot tone="ok" />Healthy</span>
                <span className="flex items-center gap-1.5"><Dot tone="warn" />Suffering from another service</span>
                <span className="flex items-center gap-1.5"><Dot tone="bad" />Root cause</span>
                <span className="flex items-center gap-1.5"><Dot tone="mute" />Down</span>
              </div>
            </div>
            <div className="flex min-h-0 flex-col rounded-lg border border-line bg-panel">
              <div className="flex items-center gap-4 border-b border-line px-4 py-2 text-xs text-mute">
                <h2 className="h-section">Timeline</h2>
                <span className="flex items-center gap-1.5"><span className="h-2 w-3 rounded-sm bg-warn" />Change</span>
                <span className="flex items-center gap-1.5"><span className="h-2 w-3 rounded-sm bg-bad" />Customer-facing error</span>
                <span className="flex items-center gap-1.5"><span className="h-2 w-3 rounded-sm bg-ok" />Kubernetes event</span>
              </div>
              <div className="min-h-0 flex-1 px-2"><Timeline changes={v.changes} k8s={v.k8s} alerts={v.alerts} /></div>
            </div>
          </section>

          <section className="min-h-0 space-y-4 overflow-y-auto pr-1" aria-label="Case">
            {v.reveal && <div className={`rounded-lg border px-4 py-3 text-sm ${v.reveal.match ? 'border-ok/60 bg-ok/10' : 'border-bad/60 bg-bad/10'}`}><b>{v.reveal.match ? 'Correct.' : 'Missed.'}</b> The injected fault was <span className="mono">{v.reveal.fault}</span> on <b>{v.reveal.expected}</b>; TraceProof named <b>{v.reveal.named ?? 'nothing'}</b>.</div>}
            {v.proof && <div className={`rounded-lg border px-4 py-3 text-sm ${v.proof.proven ? 'border-ok/60 bg-ok/10' : 'border-warn/60 bg-warn/10'}`}><b className={v.proof.proven ? 'text-ok' : 'text-warn'}>{v.proof.proven ? 'Fix proven.' : 'Fix not proven yet.'}</b> {v.proof.text}</div>}
            {v.alerts[0] && !v.verdict && <div className="flex items-center gap-3 rounded-lg border border-bad/50 bg-bad/10 px-4 py-3 text-sm"><Dot tone="bad" pulse /><span><b>{v.alerts[0].title}</b> <span className="text-mute">on {v.alerts[0].service}, from {v.alerts[0].source ?? 'logs'}</span></span></div>}

            {!active && <>
              <div className="rounded-lg border border-dashed border-line px-5 py-6">
                <h1 className="text-xl font-semibold">No open incident</h1>
                <p className="mt-1 max-w-[62ch] text-sm text-mute">Press <b className="text-ink">Investigate</b> to replay a recorded incident, or break the live shop below and let TraceProof find the cause. Every result comes from a read-only check you can re-run yourself.</p>
              </div>
              {tools}
            </>}

            <Verdict verdict={v.verdict} cause={cause} fix={v.fix} decision={v.decision} onDecide={run.approve} />
            {active && <Panel title="Investigation trail" aside={<span>Gemini suggests a check, code decides the result</span>}><Hypotheses hyps={v.hyps} /></Panel>}
            <Grouping g={v.grouping} />
            <IncidentClock v={v} changes={changes} startedAt={startedAt} live={mode === 'live'} />
            {active && tools}
            {active && (
              <div className="flex items-center gap-3 text-xs text-mute">
                <span>{tokens != null ? `${tokens.toLocaleString()} Gemini tokens` : 'No Gemini tokens used'}</span>
                <span>{v.redacted} secrets, IPs or emails removed before Gemini saw anything</span>
                <button className={btn.quiet + ' ml-auto'} onClick={() => setShowLog(!showLog)}>{showLog ? 'Hide' : 'Show'} activity log</button>
              </div>
            )}
            {showLog && <ol className="mono space-y-0.5 rounded-lg border border-line bg-panel p-3 text-xs text-mute">{v.stages.map((s, i) => <li key={i}><span className="text-ink/70">{s.ts}</span> {s.name}: {s.text}</li>)}</ol>}
          </section>
        </main>}
    </div>
  )
}
