import { useState } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import type { Hyp, Label } from '../types'
import { API } from '../useRun'
import { Highlight, Pill, btn } from './ui'

const RESULT: Record<Label, { text: string; tone: 'bad' | 'ok' | 'warn' | 'mute' }> = {
  confirmed: { text: 'Confirmed', tone: 'bad' },
  ruled_out: { text: 'Ruled out', tone: 'ok' },
  inconclusive: { text: 'Inconclusive', tone: 'warn' },
  not_checked: { text: 'Not checked', tone: 'mute' },
}

// The investigation trail: each idea, the check that tested it, and the evidence behind the result.
export default function Hypotheses({ hyps }: { hyps: Hyp[] }) {
  const [open, setOpen] = useState<string | null>(null)
  const [copied, setCopied] = useState<string | null>(null)
  const [ver, setVer] = useState<Record<string, any>>({})
  async function verifyNow(key: string, e: { cmd: string; excerpt: string; highlight?: string }) {
    setVer(v => ({ ...v, [key]: { status: 'running' } }))
    try {
      const r = await fetch(`${API}/verify`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cmd: e.cmd, excerpt: e.excerpt, highlight: e.highlight ?? '' }) }).then(r => r.json())
      setVer(v => ({ ...v, [key]: r }))
    } catch { setVer(v => ({ ...v, [key]: { status: 'error', text: 'The API is not reachable.' } })) }
  }
  if (!hyps.length) return <p className="text-sm text-mute">Ideas appear here as they are tested.</p>
  return (
    <ol className="space-y-2">
      <AnimatePresence initial={false}>
        {hyps.map((h, i) => {
          const r = h.label ? RESULT[h.label] : null
          const isOpen = open === h.id || (open == null && h.label === 'confirmed')
          return (
            <motion.li key={h.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} className={`rounded-md border ${h.label === 'confirmed' ? 'border-bad/40' : 'border-line'} bg-bg/40`}>
              <button className="flex w-full items-start gap-3 px-3 py-2.5 text-left" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? '' : h.id)}>
                <span className="mt-0.5 w-5 text-right text-xs tabular-nums text-mute">{i + 1}</span>
                <span className="flex-1">
                  <span className="block text-sm text-ink">{h.text || `${h.service}: ${h.check}`}</span>
                  <span className="text-xs text-mute">{h.service}, tested with <span className="mono">{h.check}</span></span>
                </span>
                {r ? <Pill tone={r.tone}>{r.text}</Pill> : <Pill tone="info"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-info" />Checking</Pill>}
              </button>
              {isOpen && h.evidence.length > 0 && (
                <div className="space-y-2 border-t border-line px-3 py-3 pl-11">
                  {h.summary && <p className="text-sm text-ink/80">{h.summary}</p>}
                  {h.evidence.map(e => (
                    <div key={e.id} className="rounded-md border border-line bg-bg">
                      <div className="flex items-center gap-2 border-b border-line px-2.5 py-1.5">
                        <span className="mono rounded bg-hl/15 px-1.5 text-xs text-hl">{e.id}</span>
                        <code className="flex-1 truncate text-xs text-info">{e.cmd}</code>
                        <button className={btn.quiet} onClick={() => { navigator.clipboard?.writeText(e.cmd); setCopied(e.id); setTimeout(() => setCopied(null), 1200) }}>{copied === e.id ? 'Copied' : 'Copy'}</button>
                        {e.cmd.startsWith('kubectl ') && <button className={btn.quiet + ' text-ok'} onClick={() => verifyNow(h.id + e.id, e)}>Re-run now</button>}
                      </div>
                      <pre className="mono whitespace-pre-wrap break-words px-2.5 py-2 text-xs leading-relaxed text-ink/90"><Highlight text={e.excerpt} mark={e.highlight} /></pre>
                      {ver[h.id + e.id] && (() => { const v = ver[h.id + e.id]; const ok = v.status === 'still_true'; return (
                        <div className={`border-t px-2.5 py-1.5 text-xs ${v.status === 'running' ? 'border-line text-mute' : ok ? 'border-ok/40 text-ok' : 'border-warn/40 text-warn'}`}>
                          {v.status === 'running' ? 'Re-running on the cluster…' : <>{ok ? 'Still true on the cluster. ' : ''}{v.text}{v.ts ? ` (${v.ts})` : ''}{v.snippet && <pre className="mono mt-1 whitespace-pre-wrap text-ink/80">{v.snippet}</pre>}</>}
                        </div>) })()}
                    </div>
                  ))}
                </div>
              )}
            </motion.li>
          )
        })}
      </AnimatePresence>
    </ol>
  )
}
