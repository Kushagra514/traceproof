import { useState } from 'react'
import { motion } from 'motion/react'
import { API } from '../useRun'

const EXAMPLES = [
  ['Typo in the cart database address', 'kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379'],
  ['Wrong port for the product catalog', 'kubectl set env deploy/frontend PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice:3551'],
  ['Switch off the payment service', 'kubectl scale deploy/paymentservice --replicas=0'],
  ['Selector that matches no pod', `kubectl patch svc shippingservice -p '{"spec":{"selector":{"app":"shippingservice-x"}}}'`],
  ['A harmless change (should be allowed)', 'kubectl set env deploy/cartservice LOG_LEVEL=debug'],
  ['YAML from a pull request (typo)', `# deploy/cartservice.yaml, as a pull request would ship it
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
const COLOR: Record<string, string> = { block: 'border-bad text-bad', warn: 'border-warn text-warn', allow: 'border-ok text-ok' }
const WORD: Record<string, string> = { block: 'BLOCKED', warn: 'WARNING', allow: 'ALLOWED' }

export default function Guard() {
  const [cmd, setCmd] = useState(EXAMPLES[0][1])
  const [res, setRes] = useState<any>(null)
  const [err, setErr] = useState('')
  const [live, setLive] = useState(true)
  async function check(c = cmd) {
    setErr(''); setRes(null)
    try {
      const r = await fetch(`${API}/guard`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ command: c, mode: live ? 'live' : 'fixture' }) })
      if (!r.ok) throw new Error((await r.json()).detail || r.statusText)
      setRes(await r.json())
    } catch (e: any) { setErr(String(e.message || e)) }
  }
  return (
    <div className="mx-auto max-w-4xl space-y-4 p-2">
      <div>
        <div className="text-xl font-bold">Guard: stop the incident before it happens</div>
        <p className="mt-1 text-sm text-mute">The same read-only evidence TraceProof uses to find a cause is used here to judge a change <b>before</b> it is applied. Nothing on this page changes the cluster.</p>
      </div>
      <div className="flex flex-wrap gap-2">{EXAMPLES.map(([l, c]) => <button key={l} onClick={() => { setCmd(c); check(c) }} className="rounded-lg border border-line bg-panel px-3 py-1.5 text-xs hover:text-ink text-mute">{l}</button>)}</div>
      <textarea value={cmd} onChange={e => setCmd(e.target.value)} rows={cmd.includes('\n') ? 12 : 2} className="mono w-full rounded-xl border border-line bg-panel p-3 text-sm outline-none" />
      <div className="flex items-center gap-3">
        <button onClick={() => check()} className="rounded-lg bg-bad px-5 py-2 text-sm font-bold text-white hover:brightness-110">Check this change</button>
        <label className="flex items-center gap-1.5 text-sm text-mute"><input type="checkbox" checked={live} onChange={e => setLive(e.target.checked)} />Use the live cluster (untick to use saved evidence)</label>
      </div>
      {err && <div className="text-sm text-bad">{err}</div>}
      {res && (
        <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className={`rounded-2xl border-2 bg-panel p-5 ${COLOR[res.verdict]}`}>
          <div className="text-[11px] font-bold tracking-widest">{WORD[res.verdict]}</div>
          <div className="mt-1 text-base text-ink">{res.summary}</div>
          {res.evidence.map((e: any, i: number) => (
            <div key={i} className="mono mt-3 rounded-lg bg-bg p-2 text-xs text-ink"><div className="text-info">$ {e.cmd}</div><div className="mt-1 break-words">{e.excerpt}</div></div>
          ))}
          <div className="mt-3 text-xs text-mute">{cmd.includes('\n')
            ? <>In a pull request: the GitHub check <code>.github/workflows/guard.yml</code> runs this on every changed file in <code>deploy/</code> and fails the PR when a change is blocked.</>
            : <>Same thing in a terminal: <code>./scripts/gk {cmd.replace(/^kubectl /, '')}</code> asks Guard first and applies only if it is not blocked.</>}</div>
        </motion.div>
      )}
    </div>
  )
}
