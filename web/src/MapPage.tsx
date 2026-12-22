import { useEffect, useMemo, useRef, useState } from 'react'
import { select } from 'd3-selection'
import { zoom, zoomIdentity, type ZoomTransform } from 'd3-zoom'
import { scaleThreshold } from 'd3-scale'
import 'd3-transition'
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  ChevronDown,
  Crosshair,
  Earth,
  LocateFixed,
  Minus,
  Plus,
  Search,
  Spline,
  Waypoints,
  X,
} from 'lucide-react'
import type { Atlas, Incident, Shape, ViewProps, World } from './types'
import { geographicRows, human, number, operations, placeName, rankPlaces, type Layer, type Ranking } from './data'
import { navigate, openNetwork, openRecord, useRoute } from './store'
import './map.css'

const layers = { victims: Earth, origins: Crosshair, flows: Spline }
const ramp = ['#e0e6ee', '#c2d9fd', '#92bbfb', '#578ff0', '#2862d9', '#183e9e', '#0b235f']
const color = scaleThreshold<number, string>([1, 2, 5, 10, 25, 50], ramp)
const bins = ['0', '1', '2–4', '5–9', '10–24', '25–49', '50+']
const types = { victims: 'Countries', origins: 'Origins', flows: 'Flows' }
function Flag({ code, atlas }: { code: string; atlas: Atlas }) {
  const flag = atlas.iso2[code]
  return flag ? <img className="geo-flag" src={'./flags/' + flag.toLowerCase() + '.svg'} alt="" /> : null
}

function curve(a: Shape, b: Shape) {
  const dx = b.x - a.x,
    dy = b.y - a.y
  const start = 'M' + a.x + ',' + a.y
  if (!dx && !dy) return start + 'c-26,-30 26,-30 0,0'
  const bend = Math.min(0.23, 140 / Math.hypot(dx, dy))
  const y = Math.min(520, Math.max(-30, (a.y + b.y) / 2 - dx * bend))
  return start + 'Q' + ((a.x + b.x) / 2 + dy * bend) + ',' + y + ' ' + b.x + ',' + b.y
}

function MapCanvas({
  atlas,
  world,
  ranked,
  hover,
  setHover,
  choose,
}: {
  atlas: Atlas
  world: World
  ranked: Ranking[]
  hover: string
  setHover: (id: string) => void
  choose: (id: string) => void
}) {
  const { layer, place } = useRoute()
  const svg = useRef<SVGSVGElement>(null)
  const content = useRef<SVGGElement>(null)
  const [pointer, setPointer] = useState<{ id: string; x: number; y: number }>()
  const mapZoom = useMemo(
    () =>
      zoom<SVGSVGElement, unknown>()
        .scaleExtent([1, 14])
        .translateExtent([
          [-25, -25],
          [world.width + 25, world.height + 25],
        ])
        .on('zoom', ({ transform }: { transform: ZoomTransform }) => {
          content.current?.setAttribute('transform', transform.toString())
          content.current?.style.setProperty('--inverse-zoom', String(1 / transform.k))
          setPointer(undefined)
        }),
    [world],
  )
  useEffect(() => {
    const selection = select(svg.current!)
    selection.call(mapZoom)
    return () => {
      selection.interrupt().on('.zoom', null)
    }
  }, [mapZoom])
  const adjust = (factor: number) => {
    const transition = select(svg.current!)
      .transition()
      .duration(matchMedia('(prefers-reduced-motion)').matches ? 0 : 230)
    if (factor) transition.call(mapZoom.scaleBy, factor)
    else transition.call(mapZoom.transform, zoomIdentity)
  }
  const shapes = useMemo(() => new Map(world.shapes.map((c) => [c.id, c])), [world])
  const counts = new Map(ranked.map((r) => [r.id, r.count]))
  const flows = layer === 'flows'
  const [more, setMore] = useState(false)
  const focus = hover || place
  const selected = focus.split('-')
  const routes = flows ? ranked.filter((r, i) => more || i < 16 || r.id === focus || r.id === place) : []
  const points = new Set(routes.flatMap((r) => r.id.split('-')))
  const bindings = (id: string) => ({
    onMouseMove(e: React.MouseEvent) {
      const bounds = svg.current!.getBoundingClientRect()
      setPointer({ id, x: e.clientX - bounds.left, y: e.clientY - bounds.top })
      setHover(id)
    },
    onMouseLeave() {
      setPointer(undefined)
      setHover('')
    },
    onClick() {
      if (counts.has(id)) {
        setPointer(undefined)
        setHover('')
        choose(id)
      }
    },
  })
  function region(c: Shape, dot = false) {
    const fill = selected.includes(c.id)
      ? '#0c9386'
      : flows
        ? points.has(c.id)
          ? '#a4c4f8'
          : ramp[0]
        : color(counts.get(c.id) ?? 0)
    const attrs = {
      'data-country': c.id,
      fill,
      className: 'geo-land' + (counts.has(c.id) ? ' active' : ''),
      ...(flows ? {} : bindings(c.id)),
    }
    return dot ? (
      <circle key={c.id} {...attrs} cx={c.x} cy={c.y} className="geo-dot" />
    ) : (
      <path key={c.id} {...attrs} fillRule="evenodd" d={c.path} />
    )
  }
  return (
    <>
      <svg
        ref={svg}
        className="geo-world"
        viewBox={[-16, -14, world.width + 32, world.height + 28].join(' ')}
        role="img"
        aria-label={human(layer) + ' by operation'}
        onMouseLeave={() => {
          setHover('')
          setPointer(undefined)
        }}
      >
        <g ref={content}>
          {world.shapes.map((c) => region(c))}
          {world.shapes.filter((c) => c.small && counts.has(c.id)).map((c) => region(c, true))}
          {routes
            .slice()
            .reverse()
            .map((r) => {
              const [from, to] = r.id.split('-').map((id) => shapes.get(id))
              if (!from || !to) return null
              const path = curve(from, to)
              const highlight = r.id === focus
              return (
                <g key={r.id} className="geo-route" fill="none" data-flow={r.id} {...bindings(r.id)}>
                  <path d={path} stroke="transparent" strokeWidth={10} vectorEffect="non-scaling-stroke" />
                  <path
                    d={path}
                    stroke={highlight ? '#04695f' : '#1a55d8'}
                    strokeWidth={1 + Math.sqrt(r.count) * 0.58}
                    opacity={highlight ? 1 : focus ? 0.16 : 0.62}
                    vectorEffect="non-scaling-stroke"
                  />
                  <circle cx={from.x} cy={from.y} className="geo-from" fill="#123881" />
                  <circle cx={to.x} cy={to.y} className="geo-to" fill="#089687" />
                </g>
              )
            })}
        </g>
      </svg>
      {pointer && (
        <div
          className="geo-tooltip"
          style={{
            left: pointer.x,
            top: pointer.y,
            transform:
              'translate(' +
              (pointer.x > (svg.current?.clientWidth ?? 0) * 0.6 ? 'calc(-100% - 10px)' : '10px') +
              ', ' +
              (pointer.y > 90 ? 'calc(-100% - 8px)' : '15px') +
              ')',
          }}
        >
          <strong>{placeName(pointer.id, atlas.countries)}</strong>
          <span>
            {number(counts.get(pointer.id) ?? 0)} {counts.get(pointer.id) === 1 ? 'operation' : 'operations'}
          </span>
        </div>
      )}
      <div className="geo-zoom">
        <button aria-label="Zoom in" title="Zoom in" onClick={() => adjust(1.6)}>
          <Plus />
        </button>
        <button aria-label="Zoom out" title="Zoom out" onClick={() => adjust(1 / 1.6)}>
          <Minus />
        </button>
        <button aria-label="Reset zoom" title="Reset zoom" onClick={() => adjust(0)}>
          <LocateFixed />
        </button>
      </div>
      <div className="geo-legend">
        {flows ? (
          <>
            <span>
              <i />
              Origin
            </span>
            <span>
              <i />
              Victim
            </span>
            {ranked.length > 16 && <button onClick={() => setMore(!more)}>{more ? 'Top 16' : 'All flows'}</button>}
          </>
        ) : (
          <>
            <b>Operations</b>
            <div className="geo-bins">
              {bins.map((bin, i) => (
                <span key={bin}>
                  <i style={{ background: ramp[i] }} />
                  {bin}
                </span>
              ))}
            </div>
          </>
        )}
      </div>
    </>
  )
}

function Details({ atlas, rows, place }: { atlas: Atlas; rows: Incident[]; place: string }) {
  const sectors = new Map<string, Set<string>>()
  for (const r of rows)
    for (const key of r.sectors) {
      if (!sectors.has(key)) sectors.set(key, new Set())
      sectors.get(key)!.add(r.operation)
    }
  const recent = [...rows].sort((a, b) => (b.disclosed ?? '').localeCompare(a.disclosed ?? ''))
  return (
    <div className="geo-details">
      <div className="geo-title">
        <h2>
          {place.length === 3 && <Flag atlas={atlas} code={place} />}
          {placeName(place, atlas.countries)}
        </h2>
        <button className="icon-btn" aria-label="Close selection" onClick={() => navigate({ place: '' })}>
          <X />
        </button>
      </div>
      <div className="geo-counts">
        <span>
          <b>{number(operations(rows))}</b>Operations
        </span>
        <span>
          <b>{number(rows.length)}</b>Records
        </span>
      </div>
      <div className="geo-actions">
        <button className="primary" onClick={() => navigate({ view: 'search' })}>
          <Search />
          Search
        </button>
        <button className="secondary" disabled={!rows.length} onClick={() => openNetwork('')}>
          <Waypoints />
          Network
        </button>
      </div>
      {sectors.size > 0 && (
        <>
          <h3>Top sectors</h3>
          {[...sectors]
            .sort((a, b) => b[1].size - a[1].size)
            .slice(0, 4)
            .map(([id, ids]) => (
              <div className="geo-sector" key={id}>
                {atlas.labels.sector[id] ?? human(id)} <b>{ids.size}</b>
              </div>
            ))}
        </>
      )}
      <h3>Records</h3>
      {recent.map((r) => (
        <button className="geo-story" key={r.id} onClick={() => openRecord(r.id)}>
          <span>
            {r.id} · {r.disclosed || 'Undated'}
          </span>
          {r.title}
        </button>
      ))}
      {!rows.length && <div className="empty">No records</div>}
    </div>
  )
}

function RankingPanel({
  atlas,
  ranked,
  hover,
  setHover,
  choose,
  layer,
  rows,
}: {
  atlas: Atlas
  ranked: Ranking[]
  hover: string
  setHover: (id: string) => void
  choose: (id: string) => void
  layer: Layer
  rows: Incident[]
}) {
  const [term, setTerm] = useState('')
  const [asc, setAsc] = useState(false)
  const list = ranked.filter((r) => (r.name + ' ' + r.id).toLowerCase().includes(term.trim().toLowerCase()))
  if (asc) list.reverse()
  return (
    <>
      <div className="geo-counts">
        <span>
          <b>{number(operations(rows))}</b>Operations
        </span>
        <span>
          <b>{number(ranked.length)}</b>
          {types[layer]}
        </span>
      </div>
      <label className="geo-find">
        <Search />
        <input
          type="search"
          autoComplete="off"
          aria-label="Find a country"
          placeholder="Find a country"
          value={term}
          onChange={(e) => setTerm(e.target.value)}
        />
      </label>
      <div className="geo-thead">
        <span>{layer === 'flows' ? 'Origin → Victim' : 'Country'}</span>
        <button onClick={() => setAsc(!asc)}>Operations {asc ? <ArrowUp /> : <ArrowDown />}</button>
      </div>
      <div className="geo-ranks">
        {list.map((item) => (
          <button
            className={'geo-ranking' + (item.id === hover ? ' hovered' : '')}
            key={item.id}
            onMouseEnter={() => setHover(item.id)}
            onMouseLeave={() => setHover('')}
            onFocus={() => setHover(item.id)}
            onBlur={() => setHover('')}
            onClick={() => {
              setHover('')
              choose(item.id)
            }}
          >
            <Flag code={item.id.split('-')[0]} atlas={atlas} />
            <span className="geo-name">{item.name}</span>
            {layer !== 'flows' && (
              <span className="geo-meter">
                <i style={{ width: (100 * item.count) / ranked[0].count + '%' }} />
              </span>
            )}
            <b>{item.count}</b>
          </button>
        ))}
        {!list.length && <div className="empty">{term ? 'No matches' : 'No mapped operations'}</div>}
      </div>
    </>
  )
}

export default function MapPage({ atlas, rows }: ViewProps) {
  const { layer, evidence, place, filters } = useRoute()
  const [hover, setHover] = useState('')
  const [world, setWorld] = useState<World>()
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    fetch('./world.json')
      .then((r) => r.json())
      .then(setWorld)
      .catch(() => setFailed(true))
  }, [])
  const mapped = useMemo(() => geographicRows(rows, { place: '', layer, evidence }), [rows, layer, evidence])
  const ranked = useMemo(
    () => rankPlaces(mapped, layer, atlas.countries, filters),
    [mapped, layer, atlas, filters],
  )
  const container = useRef<HTMLDivElement>(null)
  const choose = (id: string) => {
    navigate({ place: id === place ? '' : id })
    container.current?.scrollTo({ top: 0 })
  }
  return (
    <div className="geo-page" ref={container}>
      <section className="geo-stage" aria-label="World map">
        <div className="geo-controls">
          <div className="geo-layers">
            {(Object.keys(layers) as Layer[]).map((k) => {
              const Icon = layers[k]
              return (
                <button
                  key={k}
                  aria-pressed={layer === k}
                  onClick={() => {
                    setHover('')
                    navigate({ layer: k, place: '' })
                  }}
                >
                  <Icon />
                  {human(k)}
                </button>
              )
            })}
          </div>
          <label className="geo-evidence">
            <select
              aria-label="Geographic evidence"
              value={evidence}
              onChange={(e) => navigate({ evidence: e.target.value as typeof evidence })}
            >
              <option value="">All evidence</option>
              <option value="reported">Reported</option>
              <option value="inferred">Inferred</option>
            </select>
            <ChevronDown />
          </label>
        </div>
        <div className="geo-viewport">
          {world ? (
            <MapCanvas {...{ world, atlas, ranked, hover, setHover, choose }} />
          ) : (
            <div className="empty">{failed ? 'Map unavailable' : 'Loading map…'}</div>
          )}
        </div>
        <a className="geo-credit" href="https://www.naturalearthdata.com/" target="_blank" rel="noreferrer">
          Natural Earth <ArrowRight />
        </a>
      </section>
      <aside className="geo-sidebar" aria-label="Map results">
        {place ? (
          <Details
            key={place}
            atlas={atlas}
            rows={geographicRows(rows, { layer, evidence, place })}
            place={place}
          />
        ) : (
          <RankingPanel key={layer} {...{ atlas, ranked, hover, setHover, choose, layer }} rows={mapped} />
        )}
      </aside>
    </div>
  )
}
