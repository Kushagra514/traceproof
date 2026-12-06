import { useMemo } from 'react'
import { ReactFlow, Background, Handle, Position, MarkerType, type Node as RFNode, type Edge as RFEdge } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import dagre from '@dagrejs/dagre'
import type { Node, Edge } from '../types'

const COLOR = { ok: '#34d399', symptom: '#fbbf24', cause: '#fb4d6d', down: '#94a3b8' } as const
const LABEL = { ok: 'healthy', symptom: 'symptom', cause: 'ROOT CAUSE', down: 'down' } as const
const W = 190, H = 70

function ServiceNode({ data }: { data: Node }) {
  const c = COLOR[data.state]
  return (
    <div style={{ width: W, borderColor: c, boxShadow: data.state === 'cause' ? `0 0 28px ${c}88` : data.state === 'symptom' ? `0 0 14px ${c}44` : 'none' }}
      className={`rounded-xl border-2 bg-panel px-3 py-2 transition-all duration-500 ${data.state === 'cause' ? 'animate-pulse' : ''}`}>
      <Handle type="target" position={Position.Top} style={{ opacity: 0 }} />
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-semibold truncate">{data.id}</span>
        <span className="h-2.5 w-2.5 rounded-full shrink-0" style={{ background: c }} />
      </div>
      <div className="mt-1 flex justify-between text-[11px] text-mute mono">
        <span style={{ color: c }}>{LABEL[data.state]}</span>
        <span>err {(data.err * 100).toFixed(0)}% · {data.ready ?? ''}</span>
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
      const col = bad ? COLOR[state[e.t] === 'symptom' ? 'symptom' : 'cause'] : '#2a3a55'
      return { id: `${e.s}>${e.t}`, source: e.s, target: e.t, animated: bad, style: { stroke: col }, markerEnd: { type: MarkerType.ArrowClosed, color: col } }
    })
    return { rfNodes, rfEdges }
  }, [nodes, edges])

  if (!nodes.length) return <div className="grid h-full place-items-center text-mute">Start an investigation to see the service map</div>
  return (
    <ReactFlow nodes={rfNodes} edges={rfEdges} nodeTypes={nodeTypes} fitView fitViewOptions={{ padding: 0.12 }} nodesDraggable={false} nodesConnectable={false} proOptions={{ hideAttribution: true }} minZoom={0.3}>
      <Background color="#1b2740" gap={24} />
    </ReactFlow>
  )
}
