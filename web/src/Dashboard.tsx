import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { sectionFor } from './anchors'
import { number } from './data'
import { RouteLink } from './RouteLink'
import { defaults, openRecord } from './store'
import type { DashboardData, Layer, Month, Panel, Section, Text, World } from './types'
import './dashboard.css'

const repo = 'https://github.com/jfeiglin/agentic_cyberattacks'
const Data = createContext<DashboardData>(undefined!)
const useFinding = (id: string) => useContext(Data).findings[id]
const cases = (n: number) => number(n) + (n === 1 ? ' operation' : ' operations')
// Keep the reader's place when they open a number and come back.
let scrolled = 0

/** Opens the records behind a number. A zero has nothing to open. */
function FindingLink({
  id,
  className,
  children,
  hint = true,
}: {
  id: string
  className?: string
  children: ReactNode
  hint?: boolean
}) {
  const { group, label, count } = useFinding(id)
  if (!count) return <span className={className}>{children}</span>
  return (
    <RouteLink
      to={{ ...defaults, view: 'records', finding: id }}
      className={className}
      data-finding={id}
      title={hint ? `${group}: ${label}. Open ${cases(count)}` : undefined}
    >
      {children}
    </RouteLink>
  )
}

function Count({ id }: { id: string }) {
  return (
    <FindingLink id={id} className="dash-count">
      {number(useFinding(id).count)}
    </FindingLink>
  )
}

const Prose = ({ text }: { text: Text }) =>
  text.map((part, i) => (typeof part === 'string' ? part : <Count key={i} id={part.finding} />))

function Bars({ bars, of }: { bars: string[]; of?: string }) {
  const { findings } = useContext(Data)
  const max = of ? findings[of].count : Math.max(1, ...bars.map((id) => findings[id].count))
  return (
    <ul className="dash-bars">
      {bars.map((id) => (
        <li key={id}>
          <FindingLink id={id} className="dash-bar">
            <span className="dash-label">{findings[id].label}</span>
            <span className="dash-track">
              <i style={{ width: (100 * findings[id].count) / max + '%' }} />
            </span>
            <b>{number(findings[id].count)}</b>
          </FindingLink>
        </li>
      ))}
    </ul>
  )
}

const monthName = (month: string, style: 'short' | 'long') =>
  new Date(month + '-15T12:00Z').toLocaleDateString('en-GB', {
    month: style,
    year: style === 'long' ? 'numeric' : undefined,
    timeZone: 'UTC',
  })

function Months({ months, highlight }: { months: Month[]; highlight: string }) {
  const { findings } = useContext(Data)
  const [active, setActive] = useState<number>()
  const count = (id: string) => findings[id].count
  const max = Math.max(1, ...months.map((m) => count(m.total)))
  const shown = active === undefined ? undefined : months[active]
  return (
    <div className="dash-months">
      <div className="dash-legend">
        <span>
          <i data-series="highlight" /> {highlight}
        </span>
        <span>
          <i /> Other tools, or none named
        </span>
      </div>
      <div className="dash-columns" onMouseLeave={() => setActive(undefined)}>
        {months.map((m, i) => (
          <div
            className="dash-column"
            key={m.month}
            data-partial={m.partial || undefined}
            onMouseEnter={() => setActive(i)}
            onFocus={() => setActive(i)}
            onBlur={() => setActive(undefined)}
          >
            <FindingLink id={m.total} className="dash-stack" hint={false}>
              <span className="dash-plot">
                <b>{number(count(m.total))}</b>
                {!!count(m.other) && <i style={{ height: (84 * count(m.other)) / max + '%' }} />}
                {!!count(m.highlight) && (
                  <i data-series="highlight" style={{ height: (84 * count(m.highlight)) / max + '%' }} />
                )}
              </span>
              <span className="dash-month">
                {monthName(m.month, 'short')}
                {m.partial && <small>so far</small>}
              </span>
            </FindingLink>
          </div>
        ))}
        {shown && (
          <div
            className="dash-tooltip"
            data-side={active! > months.length / 2 ? 'left' : 'right'}
            style={{ left: (100 * (active! + 0.5)) / months.length + '%' }}
          >
            <span>{monthName(shown.month, 'long')}</span>
            <div>
              <i data-series="highlight" />
              <b>{number(count(shown.highlight))}</b> {highlight}
            </div>
            <div>
              <i />
              <b>{number(count(shown.other))}</b> Other
            </div>
          </div>
        )}
      </div>
      <details>
        <summary>Show as a table</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">Month</th>
              <th scope="col">{highlight}</th>
              <th scope="col">Other</th>
              <th scope="col">All</th>
            </tr>
          </thead>
          <tbody>
            {[...months].reverse().map((m) => (
              <tr key={m.month}>
                <th scope="row">{monthName(m.month, 'long')}</th>
                {[m.highlight, m.other, m.total].map((id) => (
                  <td key={id}>
                    <Count id={id} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  )
}

const ramp = ['#e0e6ee', '#c2d9fd', '#92bbfb', '#578ff0', '#2862d9', '#183e9e', '#0b235f']
const steps = [1, 2, 5, 10, 25, 50]
const bins = ['0', '1', '2–4', '5–9', '10–24', '25–49', '50+']
const shade = (n: number) => ramp[steps.filter((s) => n >= s).length]

function WorldMap({ layers }: { layers: Layer[] }) {
  const { findings, iso2 } = useContext(Data)
  const [chosen, setChosen] = useState(layers[0].id)
  const [all, setAll] = useState(false)
  const [world, setWorld] = useState<World>()
  const [failed, setFailed] = useState(false)
  const [pointer, setPointer] = useState<{ id: string; x: number; y: number; flip: boolean }>()
  useEffect(() => {
    fetch('./world.json')
      .then((r) => r.json())
      .then(setWorld)
      .catch(() => setFailed(true))
  }, [])
  const layer = layers.find((l) => l.id === chosen)!
  const listed = new Set(layer.places)
  const top = layer.places.length ? findings[layer.places[0]].count : 1
  const region = (id: string, mark: ReactNode) => {
    const key = layer.id + ':' + id
    // The list beside the map gives keyboard and screen reader users the same links.
    return listed.has(key) ? (
      <RouteLink
        key={id}
        to={{ ...defaults, view: 'records', finding: key }}
        tabIndex={-1}
        data-country={id}
        onMouseMove={(e) => {
          const box = e.currentTarget.closest('.dash-world')!.getBoundingClientRect()
          const x = e.clientX - box.left
          setPointer({ id: key, x, y: e.clientY - box.top, flip: x > box.width * 0.6 })
        }}
      >
        {mark}
      </RouteLink>
    ) : (
      <g key={id}>{mark}</g>
    )
  }
  const fill = (id: string) => shade(findings[layer.id + ':' + id]?.count ?? 0)
  return (
    <>
      <div className="dash-layers" role="group" aria-label="Show on the map">
        {layers.map((l) => (
          <button
            key={l.id}
            aria-pressed={l.id === chosen}
            onClick={() => {
              setChosen(l.id)
              setAll(false)
              setPointer(undefined)
            }}
          >
            {l.label}
          </button>
        ))}
      </div>
      <p className="dash-answer">
        <Prose text={layer.answer} />
      </p>
      <div className="dash-geo">
        <div className="dash-world" onMouseLeave={() => setPointer(undefined)}>
          {world ? (
            <svg viewBox={`0 0 ${world.width} ${world.height}`} aria-hidden="true">
              {world.shapes.map((s) => region(s.id, <path d={s.path} fill={fill(s.id)} fillRule="evenodd" />))}
              {world.shapes
                .filter((s) => s.small && listed.has(layer.id + ':' + s.id))
                .map((s) => region(s.id, <circle cx={s.x} cy={s.y} r="5" fill={fill(s.id)} />))}
            </svg>
          ) : (
            <div className="empty">{failed ? 'Map unavailable' : 'Loading map…'}</div>
          )}
          {pointer && (
            <div
              className="dash-tooltip"
              data-side={pointer.flip ? 'left' : 'right'}
              style={{ left: pointer.x, top: pointer.y }}
            >
              <span>{findings[pointer.id].label}</span>
              <b>{cases(findings[pointer.id].count)}</b>
            </div>
          )}
          <div className="dash-scale" aria-hidden="true">
            {bins.map((bin, i) => (
              <span key={bin}>
                <i style={{ background: ramp[i] }} />
                {bin}
              </span>
            ))}
          </div>
        </div>
        <div>
          <ol className="dash-places" aria-label={layer.label + ' by country'}>
            {layer.places.slice(0, all ? undefined : 10).map((id) => {
              const flag = iso2[id.split(':')[1]]
              return (
                <li key={id}>
                  <FindingLink id={id} className="dash-place">
                    {flag ? <img src={`./flags/${flag.toLowerCase()}.svg`} alt="" /> : <span />}
                    <span className="dash-label">{findings[id].label}</span>
                    <span className="dash-track">
                      <i style={{ width: (100 * findings[id].count) / top + '%' }} />
                    </span>
                    <b>{number(findings[id].count)}</b>
                  </FindingLink>
                </li>
              )
            })}
          </ol>
          {layer.places.length > 10 && (
            <button className="dash-more" aria-expanded={all} onClick={() => setAll(!all)}>
              {all ? 'Show the top 10' : `Show all ${layer.places.length} countries`}
            </button>
          )}
        </div>
      </div>
      <p className="dash-note">
        <Prose text={layer.note} />
      </p>
    </>
  )
}

function Chart({ panel }: { panel: Panel }) {
  switch (panel.kind) {
    case 'months':
      return <Months months={panel.months} highlight={panel.highlight} />
    case 'bars':
      return <Bars bars={panel.bars} of={panel.of} />
    case 'map':
      return <WorldMap layers={panel.layers} />
    case 'cases':
      return (
        <ul className="dash-cases">
          {panel.cases.map((c) => (
            <li key={c.id}>
              <button onClick={() => openRecord(c.id)}>
                <small>{c.disclosed ? monthName(c.disclosed.slice(0, 7), 'long') : 'Undated'}</small>
                {c.title}
              </button>
            </li>
          ))}
        </ul>
      )
  }
}

// These hold one chart, or one chart below the map, so it takes the full width.
const sectionsWide = new Set(['changing', 'victims', 'unknown'])

function SectionView({ section }: { section: Section }) {
  return (
    <section id={section.id} aria-labelledby={section.id + '-title'}>
      <h2 id={section.id + '-title'}>{section.question}</h2>
      {!!section.answer.length && (
        <p className="dash-answer">
          <Prose text={section.answer} />
        </p>
      )}
      <div className="dash-panels">
        {section.panels.map((panel) => (
          <article key={panel.title} data-kind={panel.kind} data-wide={sectionsWide.has(section.id) || undefined}>
            <h3>{panel.title}</h3>
            {!!panel.answer?.length && (
              <p className="dash-finding">
                <Prose text={panel.answer} />
              </p>
            )}
            <Chart panel={panel} />
            {!!panel.note?.length && (
              <p className="dash-note">
                <Prose text={panel.note} />
              </p>
            )}
          </article>
        ))}
      </div>
    </section>
  )
}

export function Dashboard({ data }: { data: DashboardData }) {
  const page = useRef<HTMLElement>(null)
  useLayoutEffect(() => {
    const jump = () => {
      const target = location.hash && document.getElementById(sectionFor(location.hash))
      if (target) target.scrollIntoView()
      return !!target
    }
    if (!jump()) page.current!.scrollTop = scrolled
    window.addEventListener('hashchange', jump)
    return () => window.removeEventListener('hashchange', jump)
  }, [])
  const date = new Date(data.date + 'T12:00Z').toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  })
  return (
    <Data value={data}>
      <main
        className="dash"
        ref={page}
        onScroll={(e) => {
          scrolled = e.currentTarget.scrollTop
        }}
      >
        <div className="dash-page">
          <div className="dash-hero">
            <h1>What public reports show about AI in cyberattacks</h1>
            <dl>
              <div>
                <dt>Attacks involving AI</dt>
                <dd>
                  <Count id="attacks" />
                </dd>
              </div>
              <div>
                <dt>Countries with victims</dt>
                <dd>{number(data.countries)}</dd>
              </div>
              <div>
                <dt>AI agents gone wrong, no attacker</dt>
                <dd>
                  <Count id="agents" />
                </dd>
              </div>
            </dl>
            <p className="dash-note">
              Publicly reported cases up to {date}, not all attacks. Related records are grouped and counted
              once. Select any number to see the records behind it.
            </p>
            <nav aria-label="Questions">
              {data.sections.map((s) => (
                <a key={s.id} href={'#' + s.id}>
                  {s.question}
                </a>
              ))}
            </nav>
          </div>
          {data.sections.map((s) => (
            <SectionView key={s.id} section={s} />
          ))}
          <footer>
            <RouteLink to={{ ...defaults, view: 'records' }}>Browse and export all records</RouteLink>
            <a href={repo + '/releases'}>Download the data</a>
            <a href={repo + '/blob/main/METHODOLOGY.md'}>Method</a>
            <a href={repo}>Source on GitHub</a>
            <span>
              Data CC BY 4.0 · Map: <a href="https://www.naturalearthdata.com/">Natural Earth</a>
            </span>
          </footer>
        </div>
      </main>
    </Data>
  )
}
