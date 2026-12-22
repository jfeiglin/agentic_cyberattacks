import { useMemo, useState, type ReactNode } from 'react'
import { Bot, BriefcaseBusiness, CalendarDays, Check, ChevronDown, SlidersHorizontal, X } from 'lucide-react'
import {
  facets,
  facetName,
  human,
  placeName,
  values,
  type Facet,
  type Filters as Selection,
  type Period,
} from './data'
import { defaults, navigate, useRoute } from './store'
import type { Atlas } from './types'
import { Modal } from './Modal'

type Group = Facet | 'dates'
const groups = { dates: 'Dates', ...facets }
const quick = { dates: CalendarDays, sector: BriefcaseBusiness, role: Bot }

function ChoicePanel({ atlas, initial, close }: { atlas: Atlas; initial: Group; close: () => void }) {
  const route = useRoute()
  const [group, selectGroup] = useState<Group>(initial)
  const [term, setTerm] = useState('')
  const [filters, setFilters] = useState<Selection>(route.filters)
  const [period, setPeriod] = useState<Period>({ date: route.date, from: route.from, to: route.to })
  const invalid = !!(period.from && period.to && period.from > period.to)
  const options = useMemo(() => {
    if (group === 'dates') return []
    const keys = new Set(atlas.records.flatMap((r) => values(r, group)))
    return [...keys]
      .map((key) => ({ key, name: facetName(atlas, group, key) }))
      .sort((a, b) => a.name.localeCompare(b.name))
  }, [atlas, group])
  function toggle(f: Facet, value: string) {
    const next = { ...filters }
    const vs = filters[f] ?? []
    next[f] = vs.includes(value) ? vs.filter((v) => v !== value) : [...vs, value]
    if (!next[f].length) delete next[f]
    setFilters(next)
  }
  const switchTo = (g: Group) => {
    selectGroup(g)
    setTerm('')
  }
  const found = options.filter((o) => (o.name + ' ' + o.key).toLowerCase().includes(term.toLowerCase().trim()))
  return (
    <Modal label="Filters" className="filter-dialog" close={close}>
      <div className="modal-head">
        <h2>Filters</h2>
        <button className="icon-btn" aria-label="Close filters" onClick={close}>
          <X />
        </button>
      </div>
      <div className="filter-body">
        <div className="filter-groups">
          {(Object.keys(groups) as Group[]).map((g) => {
            const n = g === 'dates' ? Number(!!(period.from || period.to)) : filters[g]?.length
            return (
              <button key={g} aria-pressed={g === group} onClick={() => switchTo(g)}>
                {groups[g]} {!!n && <b>{n}</b>}
              </button>
            )
          })}
        </div>
        <div className="filter-options">
          <select
            className="filter-mobile"
            aria-label="Filter category"
            value={group}
            onChange={(e) => switchTo(e.target.value as Group)}
          >
            {Object.entries(groups).map(([key, name]) => (
              <option key={key} value={key}>
                {name}
              </option>
            ))}
          </select>
          {group === 'dates' ? (
            <div className="filter-dates">
              <label>
                Date
                <select
                  value={period.date}
                  onChange={(e) => setPeriod({ ...period, date: e.target.value as Period['date'] })}
                >
                  <option value="disclosed">Disclosure</option>
                  <option value="start">Activity start</option>
                </select>
              </label>
              {(['from', 'to'] as const).map((k) => (
                <label key={k}>
                  {human(k)}
                  <input
                    type="month"
                    pattern="[0-9]{4}-(0[1-9]|1[0-2])"
                    placeholder="YYYY-MM"
                    value={period[k]}
                    onChange={(e) => setPeriod({ ...period, [k]: e.target.value })}
                  />
                </label>
              ))}
              {invalid && <div role="alert">End precedes start</div>}
            </div>
          ) : (
            <>
              <input
                type="search"
                aria-label={'Find ' + groups[group]}
                placeholder="Find…"
                value={term}
                onChange={(e) => setTerm(e.target.value)}
              />
              <div className="filter-list" key={group}>
                {found.map((o) => (
                  <label key={o.key}>
                    <input
                      type="checkbox"
                      checked={filters[group]?.includes(o.key) ?? false}
                      onChange={() => toggle(group, o.key)}
                    />
                    {o.name}
                  </label>
                ))}
                {!found.length && <div className="empty">No matches</div>}
              </div>
            </>
          )}
        </div>
      </div>
      <div className="filter-footer">
        <button
          className="clear-btn"
          onClick={() => {
            setFilters({})
            setPeriod({ date: 'disclosed', from: '', to: '' })
            setTerm('')
          }}
        >
          Clear filters
        </button>
        <button
          className="blue-btn"
          disabled={invalid}
          onClick={() => {
            const [first, second] = route.place.split('-')
            const origin = route.layer === 'victims' ? '' : first
            const country = route.layer === 'origins' ? '' : second || first
            const conflict =
              (origin && filters.origin && !filters.origin.includes(origin)) ||
              (country && filters.country && !filters.country.includes(country))
            navigate({ filters, ...period, place: conflict ? '' : route.place })
            close()
          }}
        >
          <Check />
          Apply
        </button>
      </div>
    </Modal>
  )
}

function Chip({ children, remove }: { children: ReactNode; remove: () => void }) {
  return (
    <button className="filter-chip" onClick={remove}>
      <span>{children}</span>
      <X size={14} />
    </button>
  )
}

export function Filters({ atlas }: { atlas: Atlas }) {
  const route = useRoute()
  const { view, layer, place, q, from, to, date, filters, evidence } = route
  const [panel, setPanel] = useState<Group>()
  const count = Object.values(filters).flat().length + Number(!!(from || to))
  const chips = count || (q && view !== 'search') || (view !== 'map' && (place || evidence))
  return (
    <div className="filter-bar">
      <button className="filter-button" onClick={() => setPanel('country')}>
        <SlidersHorizontal />
        Filters{!!count && <b>{count}</b>}
      </button>
      <div className="filter-strip">
        {!chips &&
          (Object.keys(quick) as (keyof typeof quick)[]).map((g) => {
            const Icon = quick[g]
            return (
              <button key={g} className="quick-btn" onClick={() => setPanel(g)}>
                <Icon />
                {g === 'dates' ? 'All dates' : g === 'sector' ? 'All sectors' : 'AI role'}
                <ChevronDown />
              </button>
            )
          })}
        {!!(from || to) && (
          <Chip remove={() => navigate({ from: '', to: '' })}>
            {date === 'start' ? 'Activity' : 'Disclosure'} {from || '…'} – {to || '…'}
          </Chip>
        )}
        {q && view !== 'search' && <Chip remove={() => navigate({ q: '' })}>“{q}”</Chip>}
        {view !== 'map' && place && (
          <Chip remove={() => navigate({ place: '' })}>
            {human(layer)} · {placeName(place, atlas.countries)}
          </Chip>
        )}
        {view !== 'map' && evidence && (
          <Chip remove={() => navigate({ evidence: '' })}>
            {human(layer)} · {human(evidence)}
          </Chip>
        )}
        {(Object.keys(filters) as Facet[]).flatMap((k) =>
          filters[k]!.map((v) => (
            <Chip
              key={k + ':' + v}
              remove={() => {
                const next = { ...filters, [k]: filters[k]!.filter((key) => key !== v) }
                if (!next[k]!.length) delete next[k]
                navigate({ filters: next })
              }}
            >
              {facets[k]} · {facetName(atlas, k, v)}
            </Chip>
          )),
        )}
      </div>
      {!!chips && (
        <button
          className="clear-btn"
          onClick={() => navigate({ ...defaults, view, layer, mode: route.mode, focus: route.focus })}
        >
          Reset
        </button>
      )}
      {atlas.date && (
        <span className="build-stamp" title={'Updated · ' + atlas.commit}>
          <i />
          {new Date(atlas.date + 'T12:00Z').toLocaleDateString('en-GB', {
            day: 'numeric',
            month: 'short',
            year: 'numeric',
            timeZone: 'UTC',
          })}
        </span>
      )}
      {panel && <ChoicePanel atlas={atlas} initial={panel} close={() => setPanel(undefined)} />}
    </div>
  )
}
