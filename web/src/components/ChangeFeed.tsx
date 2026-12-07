import { motion, AnimatePresence } from 'motion/react'
import type { Ev } from '../types'
import { secs } from '../live'
import { Panel, Pill, Dot } from './ui'

const RISK: Record<string, { word: string; tone: 'bad' | 'warn' | 'ok' }> = { danger: { word: 'Risky', tone: 'bad' }, warning: { word: 'Check', tone: 'warn' }, ok: { word: 'Fine', tone: 'ok' } }

// Every change to the cluster the moment it appears, judged by Guard.
export default function ChangeFeed({ changes }: { changes: Ev[] }) {
  const now = secs(new Date().toISOString().slice(11, 19)) ?? 0
  const recent = [...changes].reverse().slice(0, 5)
  const alarm = recent.find(c => c.risk === 'danger' && now - (secs(c.ts) ?? 0) < 120)
  return (
    <Panel title="Changes to the cluster" aside={<span className="flex items-center gap-1.5"><Dot tone="ok" pulse />Watching, each one checked by Guard</span>}>
      <AnimatePresence initial={false}>
        {alarm && (
          <motion.div key={alarm.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mb-3 rounded-md border border-bad/60 bg-bad/10 px-3 py-2 text-sm">
            <b className="text-bad">Risky change {Math.max(0, now - (secs(alarm.ts) ?? now))} s ago</b> on <b>{alarm.service}</b>: <span className="mono">{alarm.diff?.after ?? alarm.what}</span>
            <div className="mt-0.5 text-xs text-ink/80">{alarm.guard}</div>
          </motion.div>
        )}
      </AnimatePresence>
      {recent.length === 0 ? <p className="text-sm text-mute">No changes yet. Anything changed in the cluster shows up here within seconds.</p> : (
        <ul className="divide-y divide-line">
          {recent.map(c => {
            const r = RISK[c.risk] ?? RISK.ok
            return (
              <li key={c.id} className="flex items-start gap-3 py-1.5 text-sm">
                <span className="mono w-16 shrink-0 text-xs leading-5 text-mute">{c.ts}</span>
                <Pill tone={r.tone} className="shrink-0">{r.word}</Pill>
                <span className="flex-1 break-words text-ink/90"><b className="font-medium">{c.service}</b> {c.what}{c.diff ? <span className="mono text-xs text-mute"> {c.diff.before ?? '–'} → {c.diff.after ?? '–'}</span> : null}</span>
              </li>
            )
          })}
        </ul>
      )}
    </Panel>
  )
}
