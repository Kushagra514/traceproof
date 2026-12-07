import { motion } from 'motion/react'
import ReactDiffViewer from 'react-diff-viewer-continued'
import type { Ev, Hyp } from '../types'
import { btn, Pill } from './ui'

// The case conclusion: what broke, the claims that prove it (each tied to evidence), and the one fix a human must approve.
export default function Verdict({ verdict, cause, fix, decision, onDecide }: { verdict?: Ev; cause?: Hyp; fix?: Ev; decision?: Ev; onDecide: (d: 'approved' | 'rejected') => void }) {
  if (!verdict) return null
  if (!verdict.cause) return (
    <section className="rounded-lg border border-warn/50 bg-warn/5 px-5 py-4">
      <h2 className="text-lg font-semibold text-warn">Not sure what broke</h2>
      <p className="mt-1 max-w-[70ch] text-sm text-ink/85">No check could confirm a cause, so TraceProof names nothing and proposes no change. Every check it ran is listed below with its result.</p>
      {verdict.summary && <p className="mt-2 text-xs text-mute">{verdict.summary}</p>}
    </section>
  )
  const risk = verdict.kind === 'risk'
  const ev = cause?.evidence ?? []
  const diff = cause?.check === 'env_diff' && ev.length >= 2 ? { before: ev[1].excerpt, after: ev[0].excerpt } : fix?.diff
  const accent = risk ? 'border-warn/60' : 'border-bad/60'
  return (
    <motion.section initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }} className={`overflow-hidden rounded-lg border bg-panel ${accent}`}>
      <div className={`px-5 pb-4 pt-4 ${risk ? 'bg-warn/[0.06]' : 'bg-bad/[0.07]'}`}>
        <div className="flex items-center gap-2">
          <Pill tone={risk ? 'warn' : 'bad'}>{risk ? 'Risk, no outage seen' : 'Root cause'}</Pill>
          {cause && <span className="mono text-xs text-mute">confirmed by the {cause.check} check</span>}
        </div>
        <h2 className="mt-2 text-[28px] font-semibold leading-tight tracking-tight">{verdict.service}</h2>
        {verdict.impact && verdict.impact.state !== 'unknown' && <p className={`mt-1 text-sm ${risk ? 'text-warn' : 'text-mute'}`}>{verdict.impact.why}{risk ? ' It is misconfigured and will likely break later, but nobody is down now.' : ''}</p>}
        <p className="mt-3 max-w-[72ch] text-[15px] leading-relaxed text-ink/90">{verdict.summary}</p>
      </div>

      {(verdict.claims ?? []).length > 0 && (
        <div className="border-t border-line px-5 py-4">
          <h3 className="h-section mb-2">Why we know</h3>
          <ul className="space-y-2">
            {(verdict.claims ?? []).map((c: any, i: number) => (
              <li key={i} className="flex gap-3 text-sm">
                <svg className="mt-1 shrink-0 text-ok" width="14" height="14" viewBox="0 0 14 14" aria-hidden><path d="M2 7.5l3 3 7-7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></svg>
                <span className="flex-1 text-ink/90">{c.text}</span>
                <span className="flex shrink-0 gap-1">{c.evidence.map((id: string) => <span key={id} title="Evidence: a command anyone can re-run" className="mono rounded bg-hl/15 px-1.5 text-xs text-hl">{id}</span>)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {diff && <div className="border-t border-line px-5 py-4"><h3 className="h-section mb-2">What changed</h3><div className="overflow-hidden rounded-md border border-line text-xs"><ReactDiffViewer oldValue={diff.before} newValue={diff.after} splitView useDarkTheme hideLineNumbers leftTitle="Before" rightTitle="After the change" /></div></div>}

      {fix && (
        <div className="border-t border-line bg-bg/50 px-5 py-4">
          <div className="flex items-center gap-2"><h3 className="h-section">Proposed fix</h3>{typeof fix.dry_run_ok === 'boolean' && <Pill tone={fix.dry_run_ok ? 'ok' : 'warn'}>{fix.dry_run_ok ? 'Dry run passed' : 'Dry run failed'}</Pill>}</div>
          <p className="mt-1 text-[15px] font-medium">{fix.title}</p>
          <pre className="mono mt-2 overflow-x-auto rounded-md border border-line bg-bg px-3 py-2 text-xs text-info">{fix.cmd}</pre>
          <details className="mt-1 text-xs text-mute"><summary className="cursor-pointer">Dry-run output</summary><pre className="mono mt-1 whitespace-pre-wrap">{fix.dry_run}</pre></details>
          {!decision ? (
            <div className="mt-3 flex items-center gap-2">
              <button onClick={() => onDecide('approved')} className={btn.approve}>Approve and apply</button>
              <button onClick={() => onDecide('rejected')} className={btn.ghost}>Reject</button>
              <span className="ml-2 text-xs text-mute">Nothing changes until a person approves. Every decision is written to the audit log.</span>
            </div>
          ) : <p className={`mt-3 text-sm font-medium ${decision.decision === 'approved' ? 'text-ok' : 'text-warn'}`}>{decision.decision === 'approved' ? 'Approved and applied.' : 'Rejected. Nothing was changed.'} <span className="mono font-normal text-mute">{decision.output}</span></p>}
        </div>
      )}
    </motion.section>
  )
}
