import { motion, AnimatePresence } from 'motion/react'
import type { Ev } from '../types'
import { secs } from '../live'

const STYLE: Record<string, string> = { danger: 'border-bad bg-bad/10', warning: 'border-warn/60 bg-warn/5', ok: 'border-line' }
const WORD: Record<string, string> = { danger: 'RISKY', warning: 'CHECK', ok: 'OK' }

// Live change feed: every change to the cluster the moment it appears, judged by Guard.
export default function ChangeFeed({ changes }: { changes: Ev[] }) {
  const now = secs(new Date().toISOString().slice(11, 19)) ?? 0
  const recent = [...changes].reverse().slice(0, 5)
  const alarm = recent.find(c => c.risk === 'danger' && now - (secs(c.ts) ?? 0) < 120)
  return (
    <div className="rounded-xl border border-line bg-panel p-3">
      <div className="mb-2 flex items-center gap-2 text-[11px] font-bold tracking-widest text-mute">
        <span className="h-2 w-2 animate-pulse rounded-full bg-ok" /> LIVE CHANGES · each one checked by Guard as it happens
      </div>
      <AnimatePresence initial={false}>
        {alarm && (
          <motion.div key={alarm.id} initial={{ opacity: 0, scale: 0.98 }} animate={{ opacity: 1, scale: 1 }} className="mb-2 rounded-lg border-2 border-bad bg-bad/15 px-3 py-2 text-sm">
            <b className="text-bad">⚠ Risky change {Math.max(0, now - (secs(alarm.ts) ?? now))}s ago</b> on <b>{alarm.service}</b>: {alarm.diff?.after ?? alarm.what}
            <div className="text-xs text-ink/80">{alarm.guard}</div>
          </motion.div>
        )}
      </AnimatePresence>
      {recent.length === 0 ? <div className="text-xs text-mute">No changes seen yet. Change something and it shows up here within seconds.</div> : (
        <ul className="space-y-1">
          {recent.map(c => (
            <li key={c.id} className={`mono flex items-start gap-2 rounded border px-2 py-1 text-[11px] ${STYLE[c.risk] ?? STYLE.ok}`}>
              <span className="text-mute">{c.ts}</span>
              <span className={`font-bold ${c.risk === 'danger' ? 'text-bad' : c.risk === 'warning' ? 'text-warn' : 'text-ok'}`}>{WORD[c.risk] ?? 'OK'}</span>
              <span className="flex-1 break-words">{c.service}: {c.what}{c.diff ? ` (${c.diff.before ?? '–'} → ${c.diff.after ?? '–'})` : ''}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
