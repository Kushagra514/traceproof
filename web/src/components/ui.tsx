import type { ReactNode } from 'react'

// Small shared pieces so every screen speaks the same visual language.

export function Panel({ title, aside, children, className = '', tone }: { title?: ReactNode; aside?: ReactNode; children: ReactNode; className?: string; tone?: 'bad' | 'warn' | 'ok' | 'hl' }) {
  const edge = tone ? { bad: 'border-l-bad', warn: 'border-l-warn', ok: 'border-l-ok', hl: 'border-l-hl' }[tone] + ' border-l-[3px]' : ''
  return (
    <section className={`rounded-lg border border-line bg-panel ${edge} ${className}`}>
      {title && <header className="flex items-center gap-3 border-b border-line px-4 py-2.5"><h2 className="h-section">{title}</h2><div className="ml-auto flex items-center gap-2 text-xs text-mute">{aside}</div></header>}
      <div className="p-4">{children}</div>
    </section>
  )
}

const PILL: Record<string, string> = {
  bad: 'bg-bad/15 text-bad', warn: 'bg-warn/15 text-warn', ok: 'bg-ok/15 text-ok', info: 'bg-info/15 text-info', mute: 'bg-raised text-mute', hl: 'bg-hl/20 text-hl',
}
export function Pill({ tone = 'mute', children, className = '' }: { tone?: keyof typeof PILL; children: ReactNode; className?: string }) {
  return <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${PILL[tone]} ${className}`}>{children}</span>
}

export function Dot({ tone, pulse }: { tone: 'ok' | 'warn' | 'bad' | 'mute' | 'info'; pulse?: boolean }) {
  const c = { ok: 'bg-ok', warn: 'bg-warn', bad: 'bg-bad', mute: 'bg-mute', info: 'bg-info' }[tone]
  return <span className={`relative inline-flex h-2 w-2 shrink-0 rounded-full ${c}`}>{pulse && <span className={`absolute inset-0 animate-ping rounded-full opacity-60 ${c}`} />}</span>
}

export const btn = {
  primary: 'inline-flex items-center gap-2 rounded-md bg-ink px-4 py-2 text-sm font-semibold text-bg hover:bg-white disabled:opacity-40 disabled:cursor-not-allowed',
  approve: 'inline-flex items-center gap-2 rounded-md bg-ok px-4 py-2 text-sm font-semibold text-bg hover:brightness-110 disabled:opacity-40',
  ghost: 'inline-flex items-center gap-2 rounded-md border border-line px-3 py-1.5 text-sm text-ink hover:bg-raised disabled:opacity-40 disabled:cursor-not-allowed',
  quiet: 'inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-xs text-mute hover:bg-raised hover:text-ink',
}

/** Marks the exact words that prove a claim, in the highlighter colour. */
export function Highlight({ text, mark }: { text: string; mark?: string }) {
  if (!mark || !text.includes(mark)) return <>{text}</>
  const i = text.indexOf(mark)
  return <>{text.slice(0, i)}<mark className="hl">{mark}</mark>{text.slice(i + mark.length)}</>
}
