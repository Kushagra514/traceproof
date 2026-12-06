import { useState } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import type { Hyp, Label } from '../types'
import { API } from '../useRun'

const BADGE: Record<Label, { text: string; cls: string }> = {
  confirmed: { text: 'CONFIRMED', cls: 'bg-bad/20 text-bad border-bad/50' },
  ruled_out: { text: 'RULED OUT', cls: 'bg-ok/15 text-ok border-ok/40' },
  inconclusive: { text: 'INCONCLUSIVE', cls: 'bg-warn/15 text-warn border-warn/40' },
  not_checked: { text: 'NOT CHECKED', cls: 'bg-mute/15 text-mute border-mute/40' },
}

function Highlight({ text, mark }: { text: string; mark?: string }) {
  if (!mark || !text.includes(mark)) return <>{text}</>
  const i = text.indexOf(mark)
  return <>{text.slice(0, i)}<mark className="rounded bg-bad/30 px-0.5 text-ink">{mark}</mark>{text.slice(i + mark.length)}</>
}

export default function Hypotheses({ hyps }: { hyps: Hyp[] }) {
  const [open, setOpen] = useState<string | null>(null)
  const [copied, setCopied] = useState<string | null>(null)
  const [ver, setVer] = useState<Record<string, any>>({})
  async function verifyNow(key: string, e: { cmd: string; excerpt: string; highlight?: string }) {
    setVer(v => ({ ...v, [key]: { status: 'running' } }))
    try {
      const r = await fetch(`${API}/verify`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cmd: e.cmd, excerpt: e.excerpt, highlight: e.highlight ?? '' }) }).then(r => r.json())
      setVer(v => ({ ...v, [key]: r }))
    } catch { setVer(v => ({ ...v, [key]: { status: 'error', text: 'API not reachable' } })) }
  }
  return (
    <div className="space-y-2">
      <AnimatePresence initial={false}>
        {hyps.map(h => {
          const b = h.label ? BADGE[h.label] : null
          const isOpen = open === h.id || h.label === 'confirmed'
          return (
            <motion.div key={h.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="rounded-xl border border-line bg-panel">
              <button className="flex w-full items-start gap-3 p-3 text-left" onClick={() => setOpen(open === h.id ? null : h.id)}>
                <span className="mono mt-0.5 text-xs text-mute">{h.id}</span>
                <span className="flex-1">
                  <span className="block text-sm">{h.text || `${h.service}: ${h.check}`}</span>
                  <span className="mono text-[11px] text-mute">{h.service} · check: {h.check}</span>
                </span>
                {b ? <span className={`rounded-md border px-2 py-0.5 text-[11px] font-bold ${b.cls}`}>{b.text}</span>
                   : <span className="rounded-md border border-line px-2 py-0.5 text-[11px] text-mute animate-pulse">checking…</span>}
              </button>
              {isOpen && h.evidence.length > 0 && (
                <div className="space-y-2 border-t border-line p-3">
                  {h.summary && <div className="text-xs text-mute">{h.summary}</div>}
                  {h.evidence.map(e => (
                    <div key={e.id} className="rounded-lg bg-bg p-2">
                      <div className="mono flex items-center gap-2 text-[11px] text-info">
                        <span className="rounded bg-info/15 px-1">{e.id}</span>
                        <span className="flex-1 truncate">$ {e.cmd}</span>
                        <button className="rounded border border-line px-1.5 text-mute hover:text-ink" onClick={() => { navigator.clipboard?.writeText(e.cmd); setCopied(e.id); setTimeout(() => setCopied(null), 1200) }}>{copied === e.id ? 'copied' : 'copy'}</button>
                        {e.cmd.startsWith('kubectl ') && <button className="rounded border border-ok/50 px-1.5 text-ok hover:brightness-125" onClick={() => verifyNow(h.id + e.id, e)}>verify now</button>}
                      </div>
                      <div className="mono mt-1 whitespace-pre-wrap break-words text-xs"><Highlight text={e.excerpt} mark={e.highlight} /></div>
                      {ver[h.id + e.id] && (() => { const r = ver[h.id + e.id]; const ok = r.status === 'still_true'; return (
                        <div className={`mono mt-1.5 rounded border px-2 py-1 text-[11px] ${r.status === 'running' ? 'border-line text-mute' : ok ? 'border-ok/50 text-ok' : 'border-warn/50 text-warn'}`}>
                          {r.status === 'running' ? 're-running on the cluster…' : <>{ok ? '✔ ' : '⚠ '}{r.text}{r.ts ? ` (${r.ts})` : ''}{r.snippet && <pre className="mt-1 whitespace-pre-wrap text-ink/80">{r.snippet}</pre>}</>}
                        </div>) })()}
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          )
        })}
      </AnimatePresence>
      {!hyps.length && <div className="text-sm text-mute">Hypotheses appear here. Gemini proposes; our code labels them.</div>}
    </div>
  )
}
