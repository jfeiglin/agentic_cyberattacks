import { create } from 'zustand'
import { facets, type Facet, type Filters, type Period } from './data'

export type View = 'dashboard' | 'records'
export type Route = Period & {
  view: View
  finding: string
  q: string
  filters: Filters
  record: string
  mode: 'operations' | 'records'
}
export const defaults: Route = {
  view: 'dashboard',
  finding: '',
  q: '',
  date: 'disclosed',
  from: '',
  to: '',
  filters: {},
  record: '',
  mode: 'operations',
}

// The site used to have Map, Search and Network views. Turn their links into record filters.
function legacy(p: URLSearchParams, filters: Filters) {
  const place = p.get('place') ?? ''
  const layer = p.get('layer')
  if ((layer === 'flows' ? /^[A-Z]{3}-[A-Z]{3}$/ : /^[A-Z]{3}$/).test(place)) {
    const [first, second] = place.split('-')
    if (layer === 'flows' || layer === 'origins') filters.origin = [first]
    if (layer !== 'origins') filters.country = [second ?? first]
  }
  if (p.get('view') !== 'network') return ''
  const focus = p.get('focus') ?? ''
  const [, type, id] = /^(actor|org|model|harness):(.+)$/.exec(focus) ?? []
  if (id) filters[type as Facet] = [id]
  return /^C\d{3,}$/.test(focus) ? focus : ''
}

export function readRoute(search: string): Route {
  const p = new URLSearchParams(search)
  const filters: Filters = {}
  for (const key of Object.keys(facets) as Facet[]) {
    const list = p.getAll(key).filter(Boolean)
    if (list.length) filters[key] = list
  }
  const focus = legacy(p, filters)
  const month = (v: string) => (/^\d{4}-(0[1-9]|1[0-2])$/.test(v) ? v : '')
  const route: Route = {
    view: 'dashboard',
    finding: p.get('finding') ?? '',
    q: p.get('q') ?? '',
    date: p.get('date') === 'start' ? 'start' : 'disclosed',
    from: month(p.get('from') ?? ''),
    to: month(p.get('to') ?? ''),
    filters,
    record: p.get('record') || focus,
    mode: p.get('mode') === 'records' ? 'records' : 'operations',
  }
  // Only the record list has filters, so any selection opens it.
  const narrowed = route.finding || route.q || route.from || route.to || Object.keys(filters).length
  if (narrowed || ['records', 'search', 'network'].includes(p.get('view') ?? '')) route.view = 'records'
  return route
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
