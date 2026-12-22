import type { Atlas, Evidence, Incident } from './types'

export const pageSize = 25
export const nodeTypes = {
  record: 'Record',
  actor: 'Actor',
  org: 'Organization',
  model: 'Model',
  harness: 'Harness',
}
export type NodeType = keyof typeof nodeTypes
export const relations: Record<string, string> = {
  parent: 'Child of',
  same_event: 'Same event',
  distinct_from: 'Distinct from',
  possible_overlap: 'Possible overlap',
  downstream_of: 'Downstream of',
  follow_up_of: 'Follow-up of',
  actor: 'Actor',
  org: 'Victim',
  model: 'Model',
  harness: 'Harness',
}
export const statuses = {
  reported: 'Reported',
  inferred: 'Inferred',
  possible: 'Possible overlap',
  candidate: 'Candidate',
  linked: 'Record link',
}
export type GraphNode = {
  id: string
  type: NodeType
  name: string
  aliases: string[]
  record?: Incident
}
export type EdgeEvidence = Evidence & { record: string; role?: string }
export type GraphEdge = {
  id: string
  source: string
  target: string
  relation: string
  status: keyof typeof statuses
  evidence: EdgeEvidence[]
}
export type Adjacency = Map<string, Map<string, GraphEdge[]>>
export type Graph = {
  nodes: Map<string, GraphNode>
  edges: GraphEdge[]
  neighbors: Adjacency
}
export type GraphFilters = { hiddenNodes: NodeType[]; hiddenRelations: string[]; reportedOnly: boolean }
export const initialFilters: GraphFilters = { hiddenNodes: [], hiddenRelations: [], reportedOnly: false }

function connect(links: Adjacency, from: string, to: string, edge: GraphEdge) {
  const neighbors = links.get(from) ?? new Map<string, GraphEdge[]>()
  const edges = neighbors.get(to) ?? []
  edges.push(edge)
  neighbors.set(to, edges)
  links.set(from, neighbors)
}

export function adjacency(edges: GraphEdge[]): Adjacency {
  const links: Adjacency = new Map()
  for (const edge of edges) {
    connect(links, edge.source, edge.target, edge)
    connect(links, edge.target, edge.source, edge)
  }
  return links
}

function evidenceStatus(relation: string, detail: EdgeEvidence): GraphEdge['status'] {
  if (relation === 'possible_overlap') return 'possible'
  if (detail.alternative) return 'candidate'
  if (detail.status === 'reported' || detail.status === 'inferred') return detail.status
  return 'linked'
}

const symmetric = new Set(['same_event', 'possible_overlap', 'distinct_from'])

// Only records admitted by the shared filters can contribute links or evidence.
export function buildGraph(rows: Incident[], entities: Atlas['entities']): Graph {
  const nodes = new Map<string, GraphNode>()
  const links = new Map<string, GraphEdge>()
  for (const record of rows) {
    nodes.set(record.id, { id: record.id, type: 'record', name: record.title, aliases: [], record })
  }

  function add(source: string, target: string, relation: string, detail: EdgeEvidence) {
    if (!nodes.has(target) || source === target) return
    const status = evidenceStatus(relation, detail)
    if (symmetric.has(relation) && target < source) [source, target] = [target, source]
    const id = [source, relation, target, status].join('|')
    const existing = links.get(id)
    if (existing) existing.evidence.push(detail)
    else links.set(id, { id, source, target, relation, status, evidence: [detail] })
  }

  for (const record of rows) {
    const { id } = record
    for (const link of record.links) {
      const entity = entities[link.type][link.id]
      if (!entity) continue
      const key = link.type + ':' + link.id
      nodes.set(key, { id: key, type: link.type, name: entity.name, aliases: entity.aliases })
      add(id, key, link.type, { ...link, record: id })
    }
    if (record.parent) add(id, record.parent, 'parent', { record: id, sources: [] })
    for (const item of record.related) {
      add(id, item.record, item.type, { record: id, note: item.note, sources: item.sources })
    }
  }
  const edges = [...links.values()]
  return { nodes, edges, neighbors: adjacency(edges) }
}

export function chooseFocus(graph: Graph, requested: string) {
  const preferred = requested || 'C268'
  if (graph.nodes.has(preferred)) return preferred
  let focus = ''
  let most = -1
  for (const node of graph.nodes.values()) {
    if (node.type !== 'record') continue
    const count = graph.neighbors.get(node.id)?.size ?? 0
    if (count > most) {
      focus = node.id
      most = count
    }
  }
  return focus
}

// Keep the focus pinned even if other nodes of its type are hidden.
export function filterGraph(graph: Graph, root: string, filters: GraphFilters): Adjacency {
  const { hiddenNodes, hiddenRelations, reportedOnly } = filters
  if (!hiddenNodes.length && !hiddenRelations.length && !reportedOnly) return graph.neighbors
  const shown = (id: string) => root === id || !hiddenNodes.includes(graph.nodes.get(id)!.type)
  return adjacency(
    graph.edges.filter(
      (edge) =>
        (!reportedOnly || edge.status === 'reported') &&
        !hiddenRelations.includes(edge.relation) &&
        shown(edge.source) &&
        shown(edge.target),
    ),
  )
}

// Traverse only expanded nodes. Collapsing a branch removes anything no longer
// reachable. Keep all documented edges between the remaining nodes.
export function neighborhood(links: Adjacency, root: string, limits: Record<string, number>) {
  const nodes = new Set([root])
  for (const id of nodes) {
    let remaining = limits[id] ?? 0
    if (!remaining) continue
    for (const other of links.get(id)?.keys() ?? []) {
      nodes.add(other)
      if (--remaining === 0) break
    }
  }
  const edges: GraphEdge[] = []
  for (const id of nodes) {
    for (const [other, connections] of links.get(id) ?? []) {
      if (nodes.has(other) && id < other) edges.push(...connections)
    }
  }
  return { nodes, edges }
}

export function findNodes(nodes: Map<string, GraphNode>, input: string): GraphNode[] {
  const query = input.trim().toLowerCase()
  if (!query) return []
  const matches = []
  for (const node of nodes.values()) {
    const values = [node.id, node.name, ...node.aliases].map((value) => value.toLowerCase())
    let rank = 0
    if (!values.includes(query)) {
      if (values.some((value) => value.startsWith(query))) rank = 1
      else if (values.some((value) => value.includes(query))) rank = 2
      else continue
    }
    matches.push({ node, rank })
  }
  return matches
    .sort((a, b) => a.rank - b.rank)
    .slice(0, 20)
    .map((match) => match.node)
}
