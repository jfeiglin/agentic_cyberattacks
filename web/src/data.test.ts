import { describe, expect, it } from 'vitest'
import { filterRows, geographicRows, makeIndex, operations, rankPlaces } from './data'
import { defaults, readRoute, serialize } from './store'
import type { Atlas, Incident } from './types'

const sample = (r: Partial<Incident>) =>
  ({
    id: 'C100',
    operation: 'C100',
    title: 'First report',
    countries: ['USA'],
    origins: ['DEU'],
    originEvidence: { status: 'inferred' },
    countryEvidence: { status: 'reported' },
    sectors: ['retail'],
    role: 'attacker_operated_agent',
    links: [],
    ...r,
  }) as Incident
const rows = [
  sample({}),
  sample({ id: 'C101', countries: ['KOR'], origins: ['GBR'], sectors: ['education'] }),
  sample({ id: 'C102', operation: 'C102', role: 'unconfirmed' }),
  sample({ id: 'C103', operation: 'C103', role: 'unsanctioned_agent' }),
]

describe('Map', () => {
  it('uses layer-specific scopes and distinct operations', () => {
    const victims = geographicRows(rows, defaults)
    expect(operations(victims)).toBe(2)
    expect(rankPlaces(victims, 'victims', {}).map((r) => r.count)).toEqual([2, 1])
    expect(operations(geographicRows(rows, { ...defaults, layer: 'origins' }))).toBe(1)
    expect(geographicRows(rows, { ...defaults, layer: 'origins', evidence: 'reported' })).toEqual([])
  })
  it('pairs countries on a single record and only draws selected endpoints', () => {
    const flows = geographicRows(rows, { ...defaults, layer: 'flows' })
    expect(rankPlaces([...flows, flows[0]], 'flows', {})).toEqual([
      { name: 'DEU → USA', id: 'DEU-USA', count: 1 },
      { name: 'GBR → KOR', id: 'GBR-KOR', count: 1 },
    ])
    const many = sample({ countries: ['AUS', 'USA'], origins: ['CHN', 'BRA'] })
    expect(rankPlaces([many], 'flows', {}, { origin: ['CHN'], country: ['USA'] }).map((r) => r.id)).toEqual([
      'CHN-USA',
    ])
    expect(geographicRows(rows, { ...defaults, layer: 'flows', place: 'GBR-USA' })).toEqual([])
  })
})
describe('Search', () => {
  it('requires matches on the same record and model reference', () => {
    expect(filterRows(rows, { country: ['KOR'], sector: ['retail'] }, defaults)).toEqual([])
    const models = sample({
      links: [
        { id: 'a', type: 'model', status: 'reported', sources: [] },
        { id: 'b', type: 'model', status: 'inferred', sources: [] },
      ],
    })
    expect(filterRows([models], { model: ['b'], modelEvidence: ['reported'] }, defaults)).toEqual([])
    expect(filterRows([models], { model: ['a', 'b'], modelEvidence: ['reported'] }, defaults)).toEqual([models])
  })
  it('preserves partial activity dates', () => {
    const dates = ['2026', '2026-03', '2026-04-02', undefined].map((start) => sample({ start }))
    expect(filterRows(dates, {}, { date: 'start', from: '2026-03', to: '2026-03' })).toEqual([dates[1]])
  })
  it('indexes aliases and publications', () => {
    const r = sample({
      links: [{ type: 'actor', id: 'group', sources: [] }],
      victims: [],
      regions: [],
      sources: [{ role: 'primary', id: 'S001' }],
    })
    const index = makeIndex({
      records: [r],
      entities: { actor: { group: { name: 'Group', aliases: ['Bluebird'] } } },
      countries: {},
      sources: { S001: { title: 'Newspaper', url: 'https://example.org' } },
    } as unknown as Atlas)
    expect(index.search('bluebird news').map((r) => r.id)).toEqual(['C100'])
  })
})
it('round-trips deep links at the repository base path', () => {
  const route = readRoute(
    '?view=network&sector=finance&sector=retail&focus=org%3Atest&place=CHN-USA&layer=flows&expand=C268%3D25&reported=1',
  )
  expect(route.filters.sector).toEqual(['finance', 'retail'])
  expect(readRoute(serialize(route))).toEqual(route)
  expect(readRoute('?view=unknown&from=2026-88&place=invalid')).toEqual(defaults)
})
