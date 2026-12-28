import { operations } from './data'
import type { Atlas, Incident } from './types'

export type SearchMode = 'operations' | 'records'

export type SearchRow = {
  record: Incident
  matched: boolean
  total: number
  members: Incident[]
  latest: Incident
  children: SearchRow[]
}

// Keep paths to matching descendants, even when intermediate records don't match.
// Group metadata comes only from the matches. Totals include the entire subtree.
export function searchRows(all: Incident[], matches: Incident[], mode: SearchMode) {
  const expanded: Record<string, boolean> = {}
  if (mode === 'records') {
    return {
      data: matches.map((record) => ({
        record,
        matched: true,
        total: 1,
        members: [record],
        latest: record,
        children: [],
      })),
      expanded,
      operations: operations(matches),
    }
  }

  const ids = new Set(matches.map((record) => record.id))
  const byParent = new Map<string | undefined, Incident[]>()
  for (const record of all) {
    const siblings = byParent.get(record.parent) ?? []
    siblings.push(record)
    byParent.set(record.parent, siblings)
  }

  function visit(record: Incident): SearchRow {
    const descendants = (byParent.get(record.id) ?? []).map(visit)
    const children = descendants.filter((child) => child.members.length)
    const total = descendants.reduce((sum, child) => sum + child.total, 1)
    const matched = ids.has(record.id)
    if (!matched && children.length) expanded[record.id] = true
    const members = [...(matched ? [record] : []), ...children.flatMap((child) => child.members)]
    const latest = members.length
      ? members.reduce((a, b) => ((b.disclosed ?? '') > (a.disclosed ?? '') ? b : a))
      : record
    return { record, matched, total, members, latest, children }
  }

  const data = (byParent.get(undefined) ?? []).map(visit).filter((row) => row.members.length)
  return { data, expanded, operations: data.length }
}

export function primarySource(atlas: Atlas, record: Incident) {
  const ref = record.sources.find((source) => source.role === 'primary') ?? record.sources[0]
  return ref && atlas.sources[ref.id]
}

export function formatDisclosure(date?: string) {
  if (!date) return 'Unknown'
  if (date.length === 4) return date
  const [year, month, day] = date.split('-')
  const monthName = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[Number(month) - 1]
  return [day && Number(day), monthName, year].filter(Boolean).join(' ')
}

export function linkedNames(atlas: Atlas, record: Incident, type: 'model' | 'harness' | 'actor') {
  return record.links
    .filter((link) => link.type === type)
    .map((link) => {
      const name = atlas.entities[type][link.id]?.name ?? link.id
      const qualifiers = [link.status, link.alternative && 'alternative'].filter(Boolean)
      return qualifiers.length ? `${name} (${qualifiers.join(', ')})` : name
    })
}

// Quote every cell and neutralize formulas even after spreadsheet whitespace trimming.
function csvCell(value = '') {
  const unsafe = /^[\t\n\r]|^\s*[=+@\-＝＋＠－]/u.test(value)
  return `"${unsafe ? "'" : ''}${value.replaceAll('"', '""')}"`
}

export function recordsCSV(atlas: Atlas, records: Incident[]) {
  const header = [
    'id',
    'operation',
    'parent',
    'title',
    'kind',
    'disclosed',
    'activity_start',
    'activity_end',
    'ai_role',
    'autonomy',
    'actor',
    'victim_countries',
    'victim_country_status',
    'attacker_origin',
    'origin_status',
    'victim_sectors',
    'victims',
    'models',
    'harnesses',
    'summary',
    'outcome',
    'primary_source',
    'primary_source_url',
    'source_ids',
    'ai_involvement_confidence',
  ]
  const body = records.map((record) => {
    const source = primarySource(atlas, record)
    return [
      record.id,
      record.operation,
      record.parent,
      record.title,
      record.kind,
      record.disclosed,
      record.start,
      record.end,
      record.role,
      record.autonomy,
      record.actor ?? linkedNames(atlas, record, 'actor').join('; '),
      record.countries.join('; '),
      record.countryEvidence.status,
      record.origins.join('; '),
      record.originEvidence.status,
      record.sectors.join('; '),
      record.victims.join('; '),
      linkedNames(atlas, record, 'model').join('; '),
      linkedNames(atlas, record, 'harness').join('; '),
      record.summary,
      record.outcome,
      source?.title,
      source?.url,
      record.sources.map((ref) => ref.id).join('; '),
      record.aiInvolvementConfidence,
    ]
  })
  return [header, ...body].map((row) => row.map(csvCell).join(',')).join('\r\n') + '\r\n'
}
