import { useEffect, useState } from 'react'
import { API } from '../useRun'

export default function Postmortem({ runId, ready }: { runId: string | null; ready: boolean }) {
  const [md, setMd] = useState('')
  useEffect(() => { if (runId && ready) fetch(`${API}/postmortem/${runId}`).then(r => r.json()).then(d => setMd(d.markdown)) }, [runId, ready])
  if (!md) return <div className="p-8 text-mute">Finish an investigation first, then the draft postmortem appears here.</div>
  return (
    <div className="space-y-3 overflow-y-auto p-2">
      <button className="rounded-lg border border-line px-3 py-1.5 text-sm" onClick={() => navigator.clipboard?.writeText(md)}>Copy markdown</button>
      <pre className="mono whitespace-pre-wrap rounded-2xl border border-line bg-panel p-5 text-sm leading-relaxed">{md}</pre>
    </div>
  )
}
