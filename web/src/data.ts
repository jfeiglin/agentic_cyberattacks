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
export type Layer = 'victims' | 'origins' | 'flows'
export type Geo = { layer: Layer; place: string; evidence: '' | 'reported' | 'inferred' }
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

export function geographicRows(rows: Incident[], { layer, evidence, place }: Geo) {
  const [first, second] = place.split('-')
  return rows.filter((r) => {
    if (r.role === 'none' || r.role === 'unconfirmed') return false
    if (layer !== 'victims' && r.role === 'unsanctioned_agent') return false
    if (layer === 'victims')
      return (
        !!r.countries.length &&
        (!first || r.countries.includes(first)) &&
        (!evidence || r.countryEvidence.status === evidence)
      )
    if (!r.origins.length || (first && !r.origins.includes(first))) return false
    if (layer === 'origins') return !evidence || r.originEvidence.status === evidence
    if (!r.countries.length || (second && !r.countries.includes(second))) return false
    const inferred = r.originEvidence.status === 'inferred' || r.countryEvidence.status === 'inferred'
    return (
      !evidence ||
      (evidence === 'inferred'
        ? inferred
        : r.originEvidence.status === 'reported' && r.countryEvidence.status === 'reported')
    )
  })
}

export type Ranking = { id: string; count: number; name: string }
export function rankPlaces(
  rows: Incident[],
  layer: Layer,
  names: Atlas['countries'],
  filters: Filters = {},
): Ranking[] {
  // Build pairs on the same record, then deduplicate operations within each pair.
  const ids = new Map<string, Set<string>>()
  for (const r of rows) {
    const victims = r.countries.filter((c) => !filters.country || filters.country.includes(c))
    const origins = r.origins.filter((o) => !filters.origin || filters.origin.includes(o))
    const keys =
      layer === 'victims'
        ? victims
        : layer === 'origins'
          ? origins
          : origins.flatMap((o) => victims.map((c) => o + '-' + c))
    for (const key of keys) {
      if (!ids.has(key)) ids.set(key, new Set())
      ids.get(key)!.add(r.operation)
    }
  }
  return Array.from(ids, ([id, set]) => ({ id, count: set.size, name: placeName(id, names) })).sort(
    (a, b) => b.count - a.count || a.name.localeCompare(b.name, 'en'),
  )
}

export const placeName = (id: string, names: Atlas['countries']) =>
  id
    .split('-')
    .map((k) => names[k] ?? k)
    .join(' → ')
