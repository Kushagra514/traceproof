import { useMemo } from 'react'
import { ReactFlow, Background, Handle, Position, MarkerType, type Node as RFNode, type Edge as RFEdge } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import dagre from '@dagrejs/dagre'
import type { Node, Edge } from '../types'

const COLOR = { ok: '#2fcb97', symptom: '#f5a524', cause: '#ff6b5e', down: '#6b7891' } as const
const LABEL = { ok: 'Healthy', symptom: 'Affected', cause: 'Root cause', down: 'Down' } as const
const W = 220, H = 64

function ServiceNode({ data }: { data: Node }) {
  const c = COLOR[data.state]
  return (
    <div style={{ width: W, borderColor: data.state === 'ok' ? '#283347' : c, boxShadow: data.state === 'cause' ? `0 0 0 4px ${c}26, 0 0 32px ${c}55` : 'none' }}
      className="rounded-lg border bg-raised px-3 py-2 transition-all duration-500">
      <Handle type="target" position={Position.Top} style={{ opacity: 0 }} />
      <div className="flex items-center justify-between gap-2">
        <span className="truncate text-sm font-medium">{data.id}</span>
        <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: c }} />
      </div>
      <div className="mt-1 flex justify-between text-xs text-mute">
        <span style={{ color: data.state === 'ok' ? undefined : c }}>{LABEL[data.state]}</span>
        <span className="tabular-nums">{(data.err * 100).toFixed(0)}% errors{data.ready ? `, ${data.ready} ready` : ''}</span>
      </div>
      <Handle type="source" position={Position.Bottom} style={{ opacity: 0 }} />
    </div>
  )
}
const nodeTypes = { svc: ServiceNode }

export default function ServiceMap({ nodes, edges }: { nodes: Node[]; edges: Edge[] }) {
  const { rfNodes, rfEdges } = useMemo(() => {
    const g = new dagre.graphlib.Graph(); g.setGraph({ rankdir: 'TB', nodesep: 28, ranksep: 70 }); g.setDefaultEdgeLabel(() => ({}))
    nodes.forEach(n => g.setNode(n.id, { width: W, height: H }))
    edges.forEach(e => g.setEdge(e.s, e.t))
    dagre.layout(g)
    const state = Object.fromEntries(nodes.map(n => [n.id, n.state]))
    const rfNodes: RFNode[] = nodes.map(n => { const p = g.node(n.id); return { id: n.id, type: 'svc', data: n as any, position: { x: p.x - W / 2, y: p.y - H / 2 } } })
    const rfEdges: RFEdge[] = edges.map(e => {
      const bad = state[e.t] === 'cause' || state[e.t] === 'down' || (state[e.t] === 'symptom' && e.err > 0.05)
      const col = bad ? COLOR[state[e.t] === 'symptom' ? 'symptom' : 'cause'] : '#344158'
      return { id: `${e.s}>${e.t}`, source: e.s, target: e.t, animated: bad, style: { stroke: col }, markerEnd: { type: MarkerType.ArrowClosed, color: col } }
    })
    return { rfNodes, rfEdges }
  }, [nodes, edges])

  if (!nodes.length) return <div className="grid h-full place-items-center text-sm text-mute">The map appears when the live cluster is reachable or an investigation starts.</div>
  return (
    <ReactFlow nodes={rfNodes} edges={rfEdges} nodeTypes={nodeTypes} fitView fitViewOptions={{ padding: 0.12 }} nodesDraggable={false} nodesConnectable={false} proOptions={{ hideAttribution: true }} minZoom={0.3}>
      <Background color="#222c3c" gap={28} size={1.2} />
    </ReactFlow>
  )
}
