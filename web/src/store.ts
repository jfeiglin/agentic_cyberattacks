import { create } from 'zustand'
import { facets, type Facet, type Filters, type Geo, type Period } from './data'

export type Tab = 'map' | 'search' | 'network'
export type Route = Geo &
  Period & {
    view: Tab
    q: string
    filters: Filters
    focus: string
    record: string
    node: string
    expand: string
    hide: string
    omit: string
    reported: string
    mode: 'operations' | 'records'
  }
export const defaults: Route = {
  view: 'map',
  layer: 'victims',
  q: '',
  date: 'disclosed',
  from: '',
  to: '',
  evidence: '',
  node: '',
  expand: '',
  hide: '',
  omit: '',
  reported: '',
  place: '',
  filters: {},
  focus: '',
  record: '',
  mode: 'operations',
}
export function readRoute(search: string): Route {
  const p = new URLSearchParams(search)
  const f: Filters = {}
  for (const key of Object.keys(facets) as Facet[]) {
    const list = p.getAll(key).filter(Boolean)
    if (list.length) f[key] = list
  }
  const view = p.get('view'),
    layer = p.get('layer'),
    evidence = p.get('evidence')
  const month = (v: string) => (/^\d{4}-(0[1-9]|1[0-2])$/.test(v) ? v : '')
  const place = p.get('place') ?? ''
  return {
    view: view === 'network' || view === 'search' ? view : 'map',
    layer: layer === 'flows' || layer === 'origins' ? layer : 'victims',
    mode: p.get('mode') === 'records' ? 'records' : 'operations',
    evidence: evidence === 'reported' || evidence === 'inferred' ? evidence : '',
    date: p.get('date') === 'start' ? 'start' : 'disclosed',
    from: month(p.get('from') ?? ''),
    to: month(p.get('to') ?? ''),
    place: (layer === 'flows' ? /^[A-Z]{3}-[A-Z]{3}$/ : /^[A-Z]{3}$/).test(place) ? place : '',
    node: p.get('node') ?? '',
    expand: p.get('expand') ?? '',
    hide: p.get('hide') ?? '',
    omit: p.get('omit') ?? '',
    reported: p.get('reported') === '1' ? '1' : '',
    record: p.get('record') ?? '',
    focus: p.get('focus') ?? '',
    q: p.get('q') ?? '',
    filters: f,
  }
}

export function serialize(route: Route) {
  const params = new URLSearchParams()
  for (const key of Object.keys(defaults) as (keyof Route)[]) {
    if (key !== 'filters' && route[key] !== defaults[key]) params.set(key, route[key])
  }
  for (const [k, vs] of Object.entries(route.filters)) for (const v of vs) params.append(k, v)
  const query = params.toString()
  return query ? '?' + query : ''
}

export const useRoute = create<Route>(() =>
  typeof window === 'undefined' ? defaults : readRoute(location.search),
)
if (typeof window !== 'undefined')
  window.addEventListener('popstate', () => useRoute.setState(readRoute(location.search)))

export function navigate(update: Partial<Route>, replace = false) {
  const next = { ...useRoute.getState(), ...update }
  const url = location.pathname + serialize(next)
  if (url !== location.pathname + location.search) history[replace ? 'replaceState' : 'pushState'](null, '', url)
  useRoute.setState(next)
}

export const openRecord = (record: string) => navigate({ record })
export const openNetwork = (focus: string) =>
  navigate({ view: 'network', focus, record: '', node: '', expand: '' })
