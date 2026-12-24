import { describe, expect, it } from 'vitest'
import { sectionFor } from './anchors'
import { filterRows, makeIndex } from './data'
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
describe('Links', () => {
  it('round-trips the record list and its selection', () => {
    const route = readRoute('?view=records&finding=access%3Aphishing&sector=finance&sector=retail&from=2026-10&q=bank')
    expect(route).toMatchObject({ view: 'records', finding: 'access:phishing', from: '2026-10', q: 'bank' })
    expect(route.filters.sector).toEqual(['finance', 'retail'])
    expect(readRoute(serialize(route))).toEqual(route)
    expect(serialize(defaults)).toBe('')
  })
  it.each(['', '?view=map', '?view=unknown&from=2026-88&place=invalid', '?layer=flows'])(
    'opens the dashboard for %s',
    (search) => expect(readRoute(search)).toEqual(defaults),
  )
  it('turns links to the former map into filters', () => {
    const filters = (search: string) => {
      const route = readRoute(search)
      expect(route.view).toBe('records')
      return route.filters
    }
    expect(filters('?place=USA')).toEqual({ country: ['USA'] })
    expect(filters('?layer=origins&place=CHN&sector=retail')).toEqual({ origin: ['CHN'], sector: ['retail'] })
    expect(filters('?layer=flows&place=CHN-USA&country=USA')).toEqual({ origin: ['CHN'], country: ['USA'] })
    expect(filters('?country=AUS')).toEqual({ country: ['AUS'] })
    expect(filters('?view=search')).toEqual({})
  })
  it('turns links to the former network into a record or a filter', () => {
    expect(readRoute('?view=network&focus=C268&expand=C268%3D25')).toMatchObject({ view: 'records', record: 'C268' })
    expect(readRoute('?view=network&focus=harness%3Aclaude-code').filters).toEqual({ harness: ['claude-code'] })
    expect(readRoute('?view=network&focus=junk%3Aid')).toEqual({ ...defaults, view: 'records' })
    expect(readRoute('?record=C100')).toEqual({ ...defaults, record: 'C100' })
  })
  it('sends chart bookmarks to the section that covers them', () => {
    expect(['#victim-map', '#operations-by-month', '#step-outcomes', '#field-coverage'].map(sectionFor)).toEqual([
      'victims',
      'changing',
      'working',
      'unknown',
    ])
    expect(sectionFor('#agents')).toBe('agents')
  })
})
