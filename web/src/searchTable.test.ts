import { describe, expect, it } from 'vitest'
import { formatDisclosure, recordsCSV, searchRows } from './searchTable'
import type { Atlas, Incident } from './types'

function record(id: string, parent?: string, disclosed?: string): Incident {
  return {
    id,
    parent,
    disclosed,
    operation: 'A',
    title: id,
    kind: 'incident',
    sources: [],
    countries: [],
    origins: [],
    sectors: [],
    victims: [],
    links: [],
    related: [],
    countryEvidence: { sources: [] },
    originEvidence: { sources: [] },
    summary: '',
    outcome: '',
    outcomes: [],
    role: '',
    autonomy: '',
    evidence: '',
    regions: [],
  }
}

const root = record('A', undefined, '2026-10-21')
const child = record('B', 'A', '2026-11')
const grandchild = record('C', 'B', '2026-12-10')
const sibling = record('D', 'A', '2026-12-12')
const all = [sibling, child, root, grandchild]

describe('search results', () => {
  it('retains paths to matches without counting or attributing unmatched ancestors', () => {
    const { data, expanded, operations } = searchRows(all, [grandchild], 'operations')
    expect(operations).toBe(1)
    expect(expanded).toEqual({ A: true, B: true })
    expect(data).toHaveLength(1)
    expect(data[0]).toMatchObject({
      record: root,
      matched: false,
      total: 4,
      members: [grandchild],
      latest: grandchild,
      children: [{ record: child, matched: false, children: [{ record: grandchild, matched: true }] }],
    })
  })

  it('uses the latest matching disclosure and deduplicates operations', () => {
    const matches = [grandchild, root]
    const grouped = searchRows(all, matches, 'operations')
    expect(grouped.operations).toBe(1)
    expect(grouped.data[0].latest).toBe(grandchild)
    expect(grouped.data[0].members).toEqual([root, grandchild])
    const flat = searchRows(all, matches, 'records')
    expect(flat.operations).toBe(1)
    expect(flat.data.map((row) => row.record)).toEqual(matches)
    expect(flat.data.every((row) => !row.children.length)).toBe(true)
    expect(searchRows(all, [], 'operations').data).toEqual([])
  })

  it('keeps partial disclosure dates at the source precision', () => {
    expect(formatDisclosure()).toBe('Unknown')
    expect(formatDisclosure('2026')).toBe('2026')
    expect(formatDisclosure('2026-06')).toBe('Jun 2026')
    expect(formatDisclosure('2026-06-03')).toBe('3 Jun 2026')
  })

  it('exports filtered records, preserving parent IDs and escaping spreadsheet input', () => {
    const atlas: Atlas = {
      version: 1,
      commit: '',
      date: '',
      countries: {},
      iso2: {},
      labels: {},
      records: all,
      entities: { org: {}, actor: {}, model: {}, harness: {} },
      sources: { S1: { title: 'Report', url: 'https://example.org/' } },
    }
    const csv = recordsCSV(atlas, [
      {
        ...grandchild,
        title: ' =SUM(2,3)',
        actor: '\t+foo',
        summary: 'one "quote"\nand more',
        aiInvolvementConfidence: 'low',
        sources: [{ id: 'S1', role: 'primary' }],
      },
      { ...root, sources: [{ id: 'S1', role: 'primary' }] },
    ])
    const lines = csv.split('\r\n')
    expect(lines).toHaveLength(4)
    expect(lines[0]).toMatch(/"source_ids","ai_involvement_confidence"$/)
    expect(lines[1]).toMatch(/"S1","low"$/)
    expect(lines[2]).toMatch(/"S1",""$/)
    expect(csv).toContain('"C","A","B","\' =SUM(2,3)"')
    expect(csv).toContain('"\'\t+foo"')
    expect(csv).toContain('"one ""quote""\nand more"')
    expect(csv).toContain('"Report","https://example.org/","S1"')
  })
})
