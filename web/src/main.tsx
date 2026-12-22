import { Component, lazy, Suspense, useEffect, useMemo, useState, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { BookOpen, ChartColumn, Check, Globe, Link2, Search, Waypoints } from 'lucide-react'
import logo from '../atlas.svg'
import { filterRows, geographicRows, human, makeIndex } from './data'
import { navigate, openNetwork, openRecord, useRoute, type Tab } from './store'
import { Filters } from './Filters'
import { RecordPanel } from './Record'
import type { Atlas } from './types'
import './base.css'

const MapPage = lazy(() => import('./MapPage'))
const SearchPage = lazy(() => import('./Search'))
const NetworkPage = lazy(() => import('./Network'))
const tabs = { map: Globe, search: Search, network: Waypoints }
const repo = 'https://github.com/jfeiglin/agentic_cyberattacks'

function Header({ view }: { view: Tab }) {
  const [copied, setCopied] = useState(false)
  useEffect(() => {
    if (!copied) return
    const timer = window.setTimeout(() => setCopied(false), 1800)
    return () => clearTimeout(timer)
  }, [copied])
  async function share() {
    try {
      await navigator.clipboard.writeText(location.href)
      setCopied(true)
    } catch {
      window.prompt('Share link', location.href)
    }
  }
  return (
    <header className="masthead">
      <a className="atlas-brand" href="./">
        <img src={logo} alt="" width="34" />
        AI Cyberattack Atlas
      </a>
      <nav aria-label="Atlas">
        {(Object.keys(tabs) as Tab[]).map((tab) => {
          const Icon = tabs[tab]
          return (
            <button
              key={tab}
              aria-current={view === tab ? 'page' : undefined}
              onClick={() => navigate({ view: tab })}
            >
              <Icon />
              {human(tab)}
            </button>
          )
        })}
      </nav>
      <div className="mast-links">
        <a href="./charts.html" title="Chart Library" aria-label="Chart Library">
          <ChartColumn />
          <span>Chart Library</span>
        </a>
        <a
          href={repo + '/blob/main/METHODOLOGY.md'}
          title="Methodology"
          aria-label="Methodology"
          target="_blank"
          rel="noreferrer"
        >
          <BookOpen />
        </a>
        <button aria-label={copied ? 'Copied' : 'Copy link'} onClick={share} title="Copy link">
          {copied ? <Check /> : <Link2 />}
          {copied && <span role="status">Copied</span>}
        </button>
      </div>
    </header>
  )
}

function App({ atlas }: { atlas: Atlas }) {
  const { view, filters, from, to, date, q, mode, layer, place, evidence, record, focus } = useRoute()
  const getIndex = useMemo(() => {
    let index: ReturnType<typeof makeIndex>
    return () => (index ??= makeIndex(atlas))
  }, [atlas])
  const rows = useMemo(() => {
    const term = q.trim()
    const ids = /^C\d{3,}$/i.test(term)
      ? new Set([term.toUpperCase()])
      : term
        ? new Set<string>(
            getIndex()
              .search(term)
              .map((r) => r.id),
          )
        : undefined
    return filterRows(atlas.records, filters, { from, to, date }, ids)
  }, [atlas, filters, from, to, date, getIndex, q])
  const matched = useMemo(
    () => (place || evidence ? geographicRows(rows, { layer, place, evidence }) : rows),
    [rows, layer, place, evidence],
  )
  const props = { atlas, rows: matched, openRecord, openNetwork }
  const selected = record && atlas.records.find((r) => r.id === record)
  useEffect(() => {
    document.title = human(view) + ' · AI Cyberattack Atlas'
  }, [view])
  return (
    <>
      <Header view={view} />
      <Filters atlas={atlas} />
      <main>
        <Suspense fallback={<div className="empty">Loading…</div>}>
          {view === 'map' ? (
            <MapPage {...props} rows={rows} />
          ) : view === 'search' ? (
            <SearchPage
              {...props}
              mode={mode}
              setMode={(mode) => navigate({ mode })}
              query={q}
              setQuery={(q) => navigate({ q }, true)}
            />
          ) : (
            <NetworkPage {...props} focus={focus} />
          )}
        </Suspense>
      </main>
      {selected && <RecordPanel key={record} row={selected} atlas={atlas} />}
    </>
  )
}

function Failure() {
  return (
    <div className="empty">
      Atlas unavailable · <a href="./charts.html">Chart Library</a>
    </div>
  )
}
class Boundary extends Component<{ children: ReactNode }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? <Failure /> : this.props.children
  }
}

if (/^#[a-z0-9-]+$/.test(location.hash)) {
  location.replace('./charts.html' + location.hash)
} else {
  const root = createRoot(document.getElementById('root')!)
  root.render(<div className="empty">Loading atlas…</div>)
  fetch('./atlas.json')
    .then((r) => r.json())
    .then((atlas: Atlas) => {
      if (atlas.version !== 1) throw new Error('Unsupported atlas version')
      root.render(
        <Boundary>
          <App atlas={atlas} />
        </Boundary>,
      )
    })
    .catch(() => root.render(<Failure />))
}
