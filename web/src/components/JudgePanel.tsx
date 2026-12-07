import { useEffect, useRef, useState } from 'react'
import { API } from '../useRun'
import { Panel, btn } from './ui'

// Judge mode: break the shop in a way nobody announced, wait for it to fail, investigate, then reveal.
// Plus a stopwatch so a human can race TraceProof on the same fault.
export default function JudgePanel({ onInvestigate, traceproofSecs, busy }: { onInvestigate: () => void; traceproofSecs: number | null; busy: boolean }) {
  const [phase, setPhase] = useState<'idle' | 'resetting' | 'breaking' | 'waiting'>('idle')
  const [left, setLeft] = useState(0)
  const [err, setErr] = useState('')
  const [t0, setT0] = useState<number | null>(null)
  const [human, setHuman] = useState<number | null>(null)
  const [now, setNow] = useState(0)
  const timer = useRef<number | null>(null)

  useEffect(() => { if (t0 == null) return; const i = setInterval(() => setNow(Date.now() - t0), 200); return () => clearInterval(i) }, [t0])

  const post = (p: string) => fetch(`${API}${p}`, { method: 'POST' }).then(async r => { if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText); return r.json() })

  async function surprise() {
    setErr('')
    try {
      setPhase('breaking'); setHuman(null); setT0(null)
      const r = await post('/inject/random')
      let s = r.wait_seconds ?? 45; setLeft(s); setPhase('waiting')
      timer.current = window.setInterval(() => { s -= 1; setLeft(s); if (s <= 0) { clearInterval(timer.current!); setPhase('idle'); onInvestigate() } }, 1000)
    } catch (e: any) { setErr(String(e.message || e)); setPhase('idle') }
  }
  async function reset() {
    setErr(''); setPhase('resetting')
    try { await post('/reset') } catch (e: any) { setErr(String(e.message || e)) }
    setPhase('idle')
  }
  const fmt = (ms: number) => `${Math.floor(ms / 60000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, '0')}`
  return (
    <Panel title="Break the shop live" aside="Nobody is told what breaks">
      <div className="flex flex-wrap items-center gap-2">
        <button disabled={phase !== 'idle' || busy} onClick={surprise} className="inline-flex items-center gap-2 rounded-md bg-warn px-4 py-2 text-sm font-semibold text-bg hover:brightness-110 disabled:opacity-40">Break something at random</button>
        <button disabled={phase !== 'idle' || busy} onClick={reset} className={btn.ghost}>{phase === 'resetting' ? 'Repairing the shop (about 50 s)…' : 'Repair the shop'}</button>
        {phase === 'breaking' && <span className="text-sm text-mute">Breaking something…</span>}
        {phase === 'waiting' && <span className="text-sm text-warn">The shop is failing. Investigation starts in {left} s.</span>}
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-3 border-t border-line pt-3 text-sm">
        <span className="text-mute">Race a person with kubectl</span>
        {t0 == null ? <button className={btn.ghost} onClick={() => { setHuman(null); setT0(Date.now()); setNow(0) }}>Start stopwatch</button>
          : <button className={btn.ghost} onClick={() => { setHuman(now); setT0(null) }}>They found it</button>}
        <span className="mono text-lg tabular-nums">{t0 != null ? fmt(now) : human != null ? fmt(human) : '0:00'}</span>
        {human != null && traceproofSecs != null && <span className="text-ok">TraceProof {traceproofSecs.toFixed(1)} s, person {(human / 1000).toFixed(0)} s</span>}
      </div>
      {err && <p className="mt-2 text-sm text-bad">{err}. Start the API with DEMO_MODE=1 to allow breaking the shop.</p>}
    </Panel>
  )
}
