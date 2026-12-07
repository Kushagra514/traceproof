import { useState } from 'react'
import { motion } from 'motion/react'
import { API } from '../useRun'
import { btn, Pill } from './ui'

const EXAMPLES = [
  ['Typo in the cart database address', 'kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379'],
  ['Wrong port for the product catalog', 'kubectl set env deploy/frontend PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice:3551'],
  ['Switch off the payment service', 'kubectl scale deploy/paymentservice --replicas=0'],
  ['Selector that matches no pod', `kubectl patch svc shippingservice -p '{"spec":{"selector":{"app":"shippingservice-x"}}}'`],
  ['A harmless change', 'kubectl set env deploy/cartservice LOG_LEVEL=debug'],
  ['YAML from a pull request', `# deploy/cartservice.yaml, as a pull request would ship it
apiVersion: apps/v1
kind: Deployment
metadata: {name: cartservice}
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: server
        env:
        - {name: REDIS_ADDR, value: "redis-cartt:6379"}`],
]
const RESULT: Record<string, { word: string; tone: 'bad' | 'warn' | 'ok'; border: string }> = {
  block: { word: 'Blocked', tone: 'bad', border: 'border-bad/60' },
  warn: { word: 'Warning', tone: 'warn', border: 'border-warn/60' },
  allow: { word: 'Allowed', tone: 'ok', border: 'border-ok/60' },
}

export default function Guard() {
  const [cmd, setCmd] = useState(EXAMPLES[0][1])
  const [res, setRes] = useState<any>(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [live, setLive] = useState(true)
  async function check(c = cmd) {
    setErr(''); setRes(null); setBusy(true)
    try {
      const r = await fetch(`${API}/guard`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ command: c, mode: live ? 'live' : 'fixture' }) })
      if (!r.ok) throw new Error((await r.json()).detail || r.statusText)
      setRes(await r.json())
    } catch (e: any) { setErr(String(e.message || e)) } finally { setBusy(false) }
  }
  const r = res ? RESULT[res.verdict] : null
  return (
    <div className="mx-auto grid max-w-[1400px] grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-8 p-8">
      <div>
        <h1 className="text-[26px] font-semibold tracking-tight">Check a change before you make it</h1>
        <p className="mt-2 max-w-[60ch] text-[15px] text-ink/80">Guard judges a kubectl command or a manifest against the live cluster, using the same read-only evidence TraceProof uses to find causes. It never changes anything.</p>
        <h2 className="h-section mt-6">Try an example</h2>
        <div className="mt-2 flex flex-wrap gap-2">{EXAMPLES.map(([l, c]) => <button key={l} onClick={() => { setCmd(c); check(c) }} className={`rounded-full border px-3 py-1 text-sm ${cmd === c ? 'border-info/60 bg-info/10 text-ink' : 'border-line text-mute hover:text-ink'}`}>{l}</button>)}</div>
        <label className="h-section mt-6 block" htmlFor="guard-cmd">Command or manifest</label>
        <textarea id="guard-cmd" value={cmd} onChange={e => setCmd(e.target.value)} rows={cmd.includes('\n') ? 13 : 3} spellCheck={false} className="mono mt-2 w-full rounded-md border border-line bg-panel p-3 text-sm leading-relaxed outline-none focus:border-info/60" />
        <div className="mt-3 flex items-center gap-4">
          <button onClick={() => check()} disabled={busy} className={btn.primary}>{busy ? 'Checking…' : 'Check this change'}</button>
          <label className="flex items-center gap-2 text-sm text-mute"><input type="checkbox" checked={live} onChange={e => setLive(e.target.checked)} className="accent-info" />Check against the live cluster</label>
        </div>
        {err && <p className="mt-3 text-sm text-bad">{err}</p>}
      </div>
      <div className="pt-1">
        {!res && <div className="grid h-full min-h-64 place-items-center rounded-lg border border-dashed border-line p-8 text-center text-sm text-mute">The verdict and the evidence behind it appear here.</div>}
        {res && r && (
          <motion.section initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className={`rounded-lg border bg-panel ${r.border}`}>
            <div className="px-5 py-4">
              <Pill tone={r.tone}>{r.word}</Pill>
              <p className="mt-2 text-lg leading-snug">{res.summary}</p>
            </div>
            {res.evidence.length > 0 && <div className="space-y-2 border-t border-line px-5 py-4">
              <h3 className="h-section">Evidence</h3>
              {res.evidence.map((e: any, i: number) => (
                <div key={i} className="rounded-md border border-line bg-bg"><code className="block border-b border-line px-3 py-1.5 text-xs text-info">{e.cmd}</code><pre className="mono whitespace-pre-wrap break-words px-3 py-2 text-xs">{e.excerpt}</pre></div>
              ))}
            </div>}
            <p className="border-t border-line px-5 py-3 text-sm text-mute">{cmd.includes('\n')
              ? <>In a pull request, <code className="text-ink">.github/workflows/guard.yml</code> runs this on every changed file in <code className="text-ink">deploy/</code> and fails the PR when a change is blocked.</>
              : <>In a terminal, <code className="text-ink">./scripts/gk {cmd.replace(/^kubectl /, '')}</code> asks Guard first and applies the change only if it is not blocked.</>}</p>
          </motion.section>
        )}
      </div>
    </div>
  )
}
