import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { API } from '../useRun'
import { btn } from './ui'

// Draft postmortem, built only from recorded evidence of the last investigation.
export default function Postmortem({ runId, ready }: { runId: string | null; ready: boolean }) {
  const [md, setMd] = useState('')
  const [copied, setCopied] = useState(false)
  useEffect(() => { if (runId && ready) fetch(`${API}/postmortem/${runId}`).then(r => r.json()).then(d => setMd(d.markdown)).catch(() => {}) }, [runId, ready])
  if (!md) return (
    <div className="mx-auto max-w-xl p-16 text-center">
      <h1 className="text-xl font-semibold">No postmortem yet</h1>
      <p className="mt-2 text-sm text-mute">Finish an investigation in the Incident room. A draft postmortem is written from its evidence, ready to copy into your docs.</p>
    </div>
  )
  return (
    <div className="mx-auto max-w-[920px] px-8 py-8">
      <div className="mb-6 flex items-center gap-3">
        <p className="text-sm text-mute">Draft, written only from recorded evidence. Review before sharing.</p>
        <button className={btn.ghost + ' ml-auto'} onClick={() => { navigator.clipboard?.writeText(md); setCopied(true); setTimeout(() => setCopied(false), 1500) }}>{copied ? 'Copied' : 'Copy as Markdown'}</button>
      </div>
      <article className="prose-pm rounded-lg border border-line bg-panel px-10 py-8 leading-relaxed"><Markdown>{md}</Markdown></article>
    </div>
  )
}
