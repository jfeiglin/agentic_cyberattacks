import { useEffect, useEffectEvent, useRef, useState } from 'react'
import cytoscape, { type Core, type StylesheetJson } from 'cytoscape'
import fcose from 'cytoscape-fcose'
import { Maximize, Minus, Plus } from 'lucide-react'
import { nodeTypes, relations, type Graph, type GraphNode, type NodeType, type neighborhood } from './graph'

cytoscape.use(fcose)

export const nodeColors: Record<NodeType, string> = {
  record: '#285dd6',
  actor: '#c4524a',
  org: '#098579',
  model: '#7650c1',
  harness: '#ba6913',
}

const paths = {
  actor: 'M5 21v-2a7 6 0 0 1 14 0v2M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
  org: 'M4 21V4q0-1 1-1h10q1 0 1 1v17M16 10h4v11H3M8 7h.5M12 7h.5M8 11h.5M12 11h.5M8 15h.5M12 15h.5',
  model: 'M5 5h14v14H5zM9 9h6v6H9zM9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3',
  harness: 'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
}

function symbol(path: string) {
  const svg =
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><path fill="none" stroke="white" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8" d="' +
    path +
    '"/></svg>'
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg)
}

const styles: StylesheetJson = [
  {
    selector: 'node',
    style: {
      label: 'data(label)',
      width: 38,
      height: 38,
      'background-color': 'data(color)',
      'border-width': 2.5,
      'border-color': '#ffffff',
      'font-family': 'Inter Variable, Inter, sans-serif',
      'font-size': 13,
      'font-weight': 600,
      color: '#193553',
      'text-margin-y': 7,
      'text-valign': 'bottom',
      'text-outline-color': '#f9fbff',
      'text-outline-width': 2.5,
      'text-wrap': 'wrap',
      'text-max-width': '136px',
      'background-width': '52%',
      'background-height': '52%',
      'text-events': 'yes',
      'overlay-opacity': 0,
    },
  },
  ...Object.entries(paths).map(([type, path]) => ({
    selector: 'node.' + type,
    style: { 'background-image': symbol(path) },
  })),
  { selector: 'node.org', style: { shape: 'round-rectangle' } },
  { selector: 'node.harness', style: { shape: 'round-hexagon' } },
  { selector: 'node.actor', style: { shape: 'octagon' } },
  { selector: 'node.model', style: { shape: 'round-diamond', width: 45, height: 45 } },
  {
    selector: 'node.record',
    style: {
      width: 52,
      height: 52,
      'font-size': 12,
      'text-valign': 'center',
      color: '#fff',
      'text-outline-width': 0,
      'text-margin-y': 0,
    },
  },
  {
    selector: 'node.compact',
    style: {
      'font-size': 16,
      'text-max-width': '145px',
    },
  },
  { selector: 'node.record.compact', style: { width: 60, height: 60, 'font-size': 14 } },
  {
    selector: 'node.root',
    style: {
      width: 66,
      height: 66,
      'font-size': 15,
      'font-weight': 700,
      'outline-width': 1.6,
      'outline-color': 'data(color)',
      'outline-offset': 2,
    },
  },
  {
    selector: 'edge',
    style: {
      width: 1.8,
      'curve-style': 'bezier',
      'line-color': '#9aacc6',
      'line-cap': 'round',
      'overlay-opacity': 0,
    },
  },
  { selector: 'edge.reported', style: { 'line-color': '#557fca' } },
  {
    selector: 'edge.inferred',
    style: {
      'line-style': 'dashed',
      'line-dash-pattern': [6, 5],
      'line-color': '#7459ad',
    },
  },
  {
    selector: 'edge.possible,edge.candidate',
    style: {
      // Cytoscape's default dotted pattern has 1px gaps, which round caps fill.
      'line-style': 'dashed',
      'line-dash-pattern': [0.2, 5.5],
      'line-color': '#af7c47',
      width: 2.2,
    },
  },
  {
    selector: 'node.selected,node.hovered',
    style: {
      'underlay-color': 'data(color)',
      'underlay-opacity': 0.15,
      'underlay-padding': 10,
      'underlay-shape': 'ellipse',
      'z-index': 3,
    },
  },
  { selector: 'edge.selected,edge.hovered', style: { width: 3.5, 'z-index': 2 } },
  { selector: 'edge.dim', style: { opacity: 0.27 } },
  { selector: 'node.dim', style: { opacity: 0.33 } },
]

function shortName(node: GraphNode) {
  if (node.type === 'record') return node.id
  const name = node.name.split(' (')[0]
  if (name.length <= 29) return name
  return name.slice(0, 28).replace(/\s+\S*$/, '') + '…'
}

function fitGraph(cy: Core) {
  const compact = cy.width() < 510
  cy.nodes().toggleClass('compact', compact)
  cy.fit(undefined, compact ? 9 : 16)
  if (cy.zoom() > 1.25) {
    cy.zoom(1.25)
    cy.center()
  }
}

function highlight(cy: Core, active: string, hovered?: string) {
  const focus = cy.getElementById(hovered ?? active)
  const nearby = focus.group() === 'edges' ? focus.connectedNodes().union(focus) : focus.closedNeighborhood()
  cy.batch(() => {
    cy.elements().removeClass('selected hovered dim')
    cy.elements().difference(nearby).addClass('dim')
    cy.getElementById(active).addClass('selected')
    if (hovered) focus.addClass('hovered')
  })
}

type Visible = ReturnType<typeof neighborhood>

function draw(cy: Core, graph: Graph, visible: Visible, root: string) {
  // Seed fCoSE deterministically and keep the focus at the origin.
  const ids = [...visible.nodes]
  cy.batch(() => {
    cy.elements().remove()
    cy.add(
      ids.map((id, i) => {
        const node = graph.nodes.get(id)!
        const angle = (2 * Math.PI * i) / Math.max(1, ids.length - 1)
        const radius = id === root ? 0 : 150 + (i % 3) * 30
        return {
          data: { id, label: shortName(node), color: nodeColors[node.type] },
          classes: node.type + (id === root ? ' root' : ''),
          position: { x: radius * Math.cos(angle), y: radius * Math.sin(angle) },
        }
      }),
    )
    cy.add(
      visible.edges.map(({ id, source, target, status }) => ({
        data: { id, source, target },
        classes: status,
      })),
    )
  })
  if (ids.length > 2) {
    const options = {
      name: 'fcose',
      quality: 'proof',
      randomize: false,
      animate: false,
      fit: false,
      nodeDimensionsIncludeLabels: true,
      idealEdgeLength: 88,
      nodeRepulsion: 6100,
      numIter: 600,
      fixedNodeConstraint: [{ nodeId: root, position: { x: 0, y: 0 } }],
    }
    cy.layout(options).run()
    // Make use of horizontal space without stretching the nodes or their labels.
    const bounds = cy.nodes().boundingBox()
    const scale = Math.min(1.75, (cy.width() * bounds.h) / (cy.height() * bounds.w))
    if (scale > 1) cy.nodes().positions((node) => ({ x: node.position('x') * scale, y: node.position('y') }))
  }
  fitGraph(cy)
}

type CanvasProps = {
  graph: Graph
  root: string
  visible: Visible
  active: string
  select: (id: string) => void
}

export function NetworkCanvas({ graph, root, visible, active, select }: CanvasProps) {
  const host = useRef<HTMLDivElement>(null)
  const core = useRef<Core | null>(null)
  const [hover, setHover] = useState<string>()
  const [zoom, setZoom] = useState(100)
  const onSelect = useEffectEvent(select)

  useEffect(() => {
    const container = host.current!
    const cy = cytoscape({
      container,
      style: styles,
      layout: { name: 'preset' },
      minZoom: 0.08,
      maxZoom: 4,
      boxSelectionEnabled: false,
      autounselectify: true,
    })
    core.current = cy
    cy.on('tap', (event) => onSelect(event.target === cy ? root : event.target.id()))
    cy.on('mouseover', 'node, edge', (event) => {
      container.style.cursor = 'pointer'
      setHover(event.target.id())
    })
    cy.on('mouseout', 'node, edge', () => {
      container.style.cursor = 'grab'
      setHover(undefined)
    })
    cy.on('zoom', () => setZoom(Math.round(cy.zoom() * 100)))
    const observer = new ResizeObserver(() => {
      cy.resize()
      fitGraph(cy)
    })
    observer.observe(container)
    return () => {
      observer.disconnect()
      cy.destroy()
      core.current = null
    }
  }, [root])

  useEffect(() => {
    draw(core.current!, graph, visible, root)
    setHover(undefined)
  }, [graph, visible, root])

  useEffect(() => {
    highlight(core.current!, active, hover)
  }, [visible, active, hover])

  function zoomBy(factor: number) {
    const cy = core.current!
    cy.zoom({ level: cy.zoom() * factor, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } })
  }

  const node = hover && graph.nodes.get(hover)
  const edge = hover && visible.edges.find((link) => link.id === hover)
  return (
    <>
      <div className="network-canvas" ref={host} aria-hidden="true" />
      {(node || edge) && (
        <div className="network-tooltip">
          {node ? nodeTypes[node.type] + ' · ' + node.name : edge && relations[edge.relation]}
        </div>
      )}
      <div className="network-zoom network-float">
        <button type="button" title="Zoom out" aria-label="Zoom out" onClick={() => zoomBy(0.8)}>
          <Minus size={15} />
        </button>
        <span>{zoom}%</span>
        <button type="button" title="Zoom in" aria-label="Zoom in" onClick={() => zoomBy(1.25)}>
          <Plus size={15} />
        </button>
        <button type="button" title="Fit graph" aria-label="Fit graph" onClick={() => fitGraph(core.current!)}>
          <Maximize size={15} />
        </button>
      </div>
    </>
  )
}
