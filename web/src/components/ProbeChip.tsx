import { useEffect, useState } from 'react'
import { API } from '../useRun'
import { Dot } from './ui'

// The shop as a customer sees it (the synthetic probe). When it fails twice, an investigation starts by itself.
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
  const tone = !p || !p.enabled ? 'mute' : p.status == null ? 'info' : up ? 'ok' : 'bad'
  const text = !p ? 'API offline' : !p.enabled ? 'Shop watch off' : p.status == null ? 'Shop watch starting' : up ? `Shop up, ${p.ms} ms` : `Shop failing: ${p.path ?? ''} ${p.status || 'no answer'}`
  return (
    <button onClick={toggle} title="Loads the shop like a customer every 5 s and starts an investigation by itself when it fails. Click to switch on or off."
      className={`flex items-center gap-2 rounded-md border px-2.5 py-1.5 text-sm ${tone === 'bad' ? 'border-bad/60 bg-bad/10 text-bad' : 'border-line text-ink/85 hover:bg-raised'}`}>
      <Dot tone={tone as any} pulse={tone === 'bad' || tone === 'ok'} />{text}
    </button>
  )
}
