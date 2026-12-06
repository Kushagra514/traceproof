export type Evidence = { id: string; cmd: string; excerpt: string; highlight?: string }
export type Label = 'confirmed' | 'ruled_out' | 'inconclusive' | 'not_checked'
export type Ev = { type: string; ts?: string; [k: string]: any }
export type Node = { id: string; state: 'ok' | 'symptom' | 'cause' | 'down'; err: number; ready?: string }
export type Edge = { s: string; t: string; err: number }
export type Hyp = { id: string; text: string; rank: number; service: string; check: string; label?: Label; summary?: string; evidence: Evidence[] }

export type View = {
  nodes: Node[]; edges: Edge[]
  hyps: Hyp[]
  changes: Ev[]; k8s: Ev[]; alerts: Ev[]; stages: Ev[]
  verdict?: Ev; fix?: Ev; decision?: Ev; usage?: Ev; proof?: Ev; reveal?: Ev; grouping?: Ev; marks?: Ev
  redacted: number
}

export function reduce(events: Ev[]): View {
  const v: View = { nodes: [], edges: [], hyps: [], changes: [], k8s: [], alerts: [], stages: [], redacted: 0 }
  for (const e of events) {
    switch (e.type) {
      case 'topology': v.nodes = e.nodes; v.edges = e.edges; break
      case 'hypothesis': v.hyps.push({ id: e.id, text: e.text, rank: e.rank, service: e.service, check: e.check, evidence: [] }); break
      case 'check_result': { const h = v.hyps.find(x => x.id === e.hypothesis); if (h) { h.label = e.label; h.summary = e.summary; h.evidence = e.evidence } break }
      case 'change': v.changes.push(e); break
      case 'k8s_event': v.k8s.push(e); break
      case 'alert': v.alerts.push(e); break
      case 'stage': v.stages.push(e); if (e.redacted) v.redacted = e.redacted; break
      case 'verdict': v.verdict = e; break
      case 'fix_proposed': v.fix = e; break
      case 'fix_decision': v.decision = e; break
      case 'usage': v.usage = e; break
      case 'proof_of_fix': v.proof = e; break
      case 'reveal': v.reveal = e; break
      case 'grouping': v.grouping = e; break
      case 'marks': v.marks = e; break
    }
  }
  return v
}
