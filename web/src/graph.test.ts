import { describe, expect, it } from 'vitest'
import { buildGraph, chooseFocus, filterGraph, findNodes, initialFilters, neighborhood, pageSize } from './graph'
import type { Atlas, Incident } from './types'

const entities: Atlas['entities'] = {
  org: { shared: { name: 'Shared Inc.', aliases: [] } },
  actor: { shared: { name: 'Group B', aliases: ['Alias'] } },
  harness: { test: { name: 'Harness', aliases: [] } },
  model: { test: { name: 'Model', aliases: [] } },
}

function record(id: string, overrides: Partial<Incident> = {}): Incident {
  return { id, title: 'Record ' + id, links: [], related: [], ...overrides } as Incident
}

const c1 = record('C001', {
  links: [
    { type: 'org', id: 'shared', sources: [], role: 'direct' },
    { type: 'actor', id: 'shared', sources: [] },
    { type: 'model', id: 'test', sources: ['S1'], status: 'reported' },
    { type: 'harness', id: 'test', sources: [], status: 'inferred' },
  ],
  related: [{ type: 'possible_overlap', record: 'C002', sources: ['S2'] }],
})
const c2 = record('C002', {
  links: [{ type: 'model', id: 'test', sources: ['S3'], status: 'inferred', alternative: true }],
  related: [{ type: 'possible_overlap', record: 'C001', sources: ['S4'], note: 'Unconfirmed' }],
})
const c3 = record('C003', { parent: 'C001' })
const graph = buildGraph([c1, c2, c3], entities)

describe('network', () => {
  it('uses namespaced IDs, resolves aliases and falls back to the best-connected filtered record', () => {
    expect(graph.nodes.get('org:shared')?.name).toBe('Shared Inc.')
    expect(findNodes(graph.nodes, 'Alias')[0].id).toBe('actor:shared')
    expect(findNodes(graph.nodes, 'c001')[0].id).toBe('C001')
    expect(chooseFocus(graph, 'C268')).toBe('C001')
    expect(chooseFocus(graph, 'model:test')).toBe('model:test')
    expect(chooseFocus(buildGraph([c1, record('C268')], entities), '')).toBe('C268')
    expect(chooseFocus(buildGraph([], entities), '')).toBe('')
  })

  it('merges reciprocal overlap notes without inventing links or including filtered records', () => {
    const edges = graph.neighbors.get('C002')!.get('C001')!
    expect(edges).toHaveLength(1)
    expect(edges[0].status).toBe('possible')
    expect(edges[0].evidence.map((e) => e.sources)).toEqual([['S2'], ['S4']])
    expect(edges[0].evidence[1].note).toBe('Unconfirmed')
    expect(graph.neighbors.get('C003')!.get('C001')![0].source).toBe('C003')
    expect(graph.neighbors.get('actor:shared')!.has('model:test')).toBe(false)
    const filtered = buildGraph([c2, c3], entities)
    expect([...filtered.nodes.keys()]).toEqual(['C002', 'C003', 'model:test'])
    expect(filtered.edges).toHaveLength(1)
    expect(filtered.edges[0].status).toBe('candidate')
  })

  it('keeps reported links separate from inferred, alternative and unspecified links', () => {
    const links = filterGraph(graph, 'C001', { ...initialFilters, reportedOnly: true })
    expect([...links.keys()]).toEqual(['C001', 'model:test'])
    expect(links.get('C001')!.get('model:test')![0].evidence[0].sources).toEqual(['S1'])
    const visible = filterGraph(graph, 'C001', {
      ...initialFilters,
      hiddenNodes: ['actor', 'org'],
      hiddenRelations: ['possible_overlap', 'parent'],
    })
    expect([...visible.get('C001')!.keys()]).toEqual(['model:test', 'harness:test'])
  })

  it('shows induced edges, removing disconnected branches when collapsed', () => {
    const { neighbors } = graph
    expect(neighborhood(neighbors, 'C003', { C003: 25 }).nodes.size).toBe(2)
    const expanded = neighborhood(neighbors, 'C003', { C003: 25, C001: 25 })
    expect(expanded.edges).toHaveLength(graph.edges.length)
    expect(neighborhood(neighbors, 'C003', { C001: 25 }).nodes.size).toBe(1)
  })

  it('pages high-degree nodes by distinct neighbor', () => {
    const many = Array.from({ length: 61 }, (_, i) => record('R' + i, { parent: 'C001' }))
    const { neighbors } = buildGraph([record('C001'), ...many], entities)
    expect(neighborhood(neighbors, 'C001', { C001: pageSize }).nodes.size).toBe(26)
    expect(neighborhood(neighbors, 'C001', { C001: 2 * pageSize }).nodes.size).toBe(51)
    expect(neighborhood(neighbors, 'C001', { C001: 3 * pageSize }).nodes.size).toBe(62)
  })
})
