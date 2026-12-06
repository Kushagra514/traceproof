import { useEffect, useState } from 'react'
import { API } from '../useRun'

// Shows the shop as a customer sees it (the synthetic probe) and lets the probe start investigations by itself.
export default function ProbeChip({ onAutoRun }: { onAutoRun: (id: string) => void }) {
  const [p, setP] = useState<any>(null)
  useEffect(() => {
    const s = new EventSource(`${API}/auto/stream`)
    s.onmessage = m => { const d = JSON.parse(m.data); if (d.type === 'auto_run') onAutoRun(d.run_id); else setP(d) }
    s.onerror = () => setP(null)
    return () => s.close()
  }, [onAutoRun])
  const toggle = () => fetch(`${API}/probe`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ on: !p?.enabled }) })
  const up = p?.ok
  const col = !p?.enabled ? 'border-line text-mute' : up ? 'border-ok/60 text-ok' : 'border-bad text-bad animate-pulse'
  return (
    <button onClick={toggle} title="Click to switch the automatic shop check on or off" className={`mono rounded-lg border px-2.5 py-1 text-xs ${col}`}>
      {!p ? 'probe: API offline' : !p.enabled ? 'auto-detect: off' : p.status == null ? 'auto-detect: starting…' : up ? `shop OK · ${p.status} · ${p.ms}ms` : `shop FAILING · ${p.status || 'no answer'} ${p.path ?? ''} (${p.fails}x)`}
    </button>
  )
}
