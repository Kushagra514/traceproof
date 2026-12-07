import { motion } from 'motion/react'
import ReactDiffViewer from 'react-diff-viewer-continued'
import type { Ev, Hyp } from '../types'

export default function Verdict({ verdict, cause, fix, decision, onDecide }: { verdict?: Ev; cause?: Hyp; fix?: Ev; decision?: Ev; onDecide: (d: 'approved' | 'rejected') => void }) {
  if (!verdict) return null
  if (!verdict.cause) return <div className="rounded-xl border border-warn/40 bg-warn/10 p-4 text-warn">No check confirmed a cause. Nothing is proposed.<div className="mt-1 text-sm text-mute">{verdict.summary}</div></div>
  const risk = verdict.kind === 'risk'
  const ev = cause?.evidence ?? []
  const diff = cause?.check === 'env_diff' && ev.length >= 2 ? { before: ev[1].excerpt, after: ev[0].excerpt } : fix?.diff
  return (
    <motion.div initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} className={`rounded-2xl border-2 bg-panel p-5 ${risk ? 'border-warn/70 shadow-[0_0_40px_#fbbf2433]' : 'border-bad/70 shadow-[0_0_40px_#fb4d6d33]'}`}>
      <div className={`text-[11px] font-bold tracking-widest ${risk ? 'text-warn' : 'text-bad'}`}>{risk ? 'RISK · NO OUTAGE SEEN' : 'ROOT CAUSE'}</div>
      <div className="mt-1 text-2xl font-bold">{verdict.service}</div>
      {verdict.impact && verdict.impact.state !== 'unknown' && <div className={`mt-1 text-xs ${risk ? 'text-warn' : 'text-mute'}`}>{verdict.impact.why}{risk ? ' This is misconfigured and will likely break later; nobody is down now.' : ''}</div>}
      <p className="mt-2 text-sm leading-relaxed">{verdict.summary}</p>
      <ul className="mt-3 space-y-1.5">
        {(verdict.claims ?? []).map((c: any, i: number) => (
          <li key={i} className="flex gap-2 text-sm"><span className="text-ok">✓</span><span className="flex-1">{c.text}</span>
            <span className="mono flex gap-1">{c.evidence.map((id: string) => <span key={id} className="rounded bg-info/15 px-1 text-[11px] text-info">{id}</span>)}</span></li>
        ))}
      </ul>
      {diff && <div className="mt-4 overflow-hidden rounded-lg border border-line text-xs"><ReactDiffViewer oldValue={diff.before} newValue={diff.after} splitView useDarkTheme hideLineNumbers leftTitle="before" rightTitle="after (the change)" /></div>}
      {fix && (
        <div className="mt-4 rounded-xl border border-line bg-bg p-3">
          <div className="text-[11px] font-bold tracking-widest text-mute">PROPOSED FIX · human approval required</div>
          <div className="mt-1 text-sm font-semibold">{fix.title}</div>
          <div className="mono mt-1 text-xs text-info">$ {fix.cmd}</div>
          <div className="mono mt-1 whitespace-pre-wrap text-[11px] text-mute">dry run: {fix.dry_run}</div>
          {!decision ? (
            <div className="mt-3 flex gap-2">
              <button onClick={() => onDecide('approved')} className="rounded-lg bg-ok px-4 py-2 text-sm font-bold text-black hover:brightness-110">Approve & apply</button>
              <button onClick={() => onDecide('rejected')} className="rounded-lg border border-line px-4 py-2 text-sm text-mute hover:text-ink">Reject</button>
            </div>
          ) : <div className={`mt-3 text-sm font-bold ${decision.decision === 'approved' ? 'text-ok' : 'text-warn'}`}>{decision.decision === 'approved' ? '✔ Approved by human' : '✖ Rejected'} <span className="mono font-normal text-mute">{decision.output}</span></div>}
        </div>
      )}
    </motion.div>
  )
}
