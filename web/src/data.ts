import MiniSearch from 'minisearch'
import type { Atlas, Incident } from './types'

export const facets = {
  country: 'Victim country',
  origin: 'Origin',
  sector: 'Sector',
  role: 'AI role',
  org: 'Organization',
  actor: 'Actor',
  model: 'Model',
  harness: 'Tool',
  autonomy: 'Autonomy',
  kind: 'Record type',
  outcome: 'Step outcome',
  modelEvidence: 'Model evidence',
}
export type Facet = keyof typeof facets
export type Filters = Partial<Record<Facet, string[]>>
export type Period = { date: 'disclosed' | 'start'; from: string; to: string }
export const number = (n: number) => n.toLocaleString('en-US')
export const human = (s: string) => s.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())
export const operations = (rows: Incident[]) => new Set(rows.map((r) => r.operation)).size

export function makeIndex(atlas: Atlas) {
  const index = new MiniSearch({
    fields: ['id', 'title', 'text'],
    searchOptions: { prefix: true, combineWith: 'AND', boost: { id: 10, title: 3 } },
  })
  for (const r of atlas.records) {
    const entities = r.links.flatMap((l) => {
      const e = atlas.entities[l.type][l.id]
      return e ? [l.id, e.name, ...e.aliases, e.family] : []
    })
    const places = [...r.countries, ...r.origins].flatMap((id) => [id, atlas.countries[id]])
    const publications = r.sources.map((s) => atlas.sources[s.id]?.title)
    index.add({
      id: r.id,
      title: r.title,
      text: [
        r.summary,
        r.outcome,
        r.evidence,
        r.actor,
        ...r.victims,
        ...entities,
        ...places,
        ...r.regions,
        ...publications,
      ].join(' '),
    })
  }
  return index
}

export function values(row: Incident, facet: Facet) {
  switch (facet) {
    case 'role':
    case 'kind':
    case 'autonomy':
      return [row[facet]]
    case 'sector':
      return row.sectors
    case 'origin':
      return row.origins
    case 'country':
      return row.countries
    case 'outcome':
      return row.outcomes
    case 'modelEvidence':
      return row.links.flatMap((l) => (l.type === 'model' && l.status ? [l.status] : []))
    default:
      return row.links.filter((l) => l.type === facet).map((l) => l.id)
  }
}

export function facetName(atlas: Atlas, facet: Facet, key: string) {
  if (facet === 'country' || facet === 'origin') return atlas.countries[key] ?? key
  if (facet === 'actor' || facet === 'org' || facet === 'harness' || facet === 'model')
    return atlas.entities[facet][key]?.name ?? key
  return atlas.labels[facet]?.[key] ?? human(key)
}

export function filterRows(rows: Incident[], filters: Filters, { from, to, date }: Period, ids?: Set<string>) {
  const keys = Object.keys(filters) as Facet[]
  return rows.filter((row) => {
    if (ids && !ids.has(row.id)) return false
    if (from || to) {
      // Match only to recorded precision. A year-only date cannot answer a monthly query.
      const d = row[date]
      if (!d || d.length < 7 || (from && d.slice(0, 7) < from) || (to && d.slice(0, 7) > to)) return false
    }
    if (
      filters.model &&
      filters.modelEvidence &&
      !row.links.some(
        (l) =>
          l.type === 'model' && filters.model!.includes(l.id) && filters.modelEvidence!.includes(l.status ?? ''),
      )
    )
      return false
    return keys.every((key) => values(row, key).some((value) => filters[key]!.includes(value)))
  })
}
