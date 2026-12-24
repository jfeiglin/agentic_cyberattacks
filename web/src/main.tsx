import { Component, lazy, Suspense, useEffect, useState, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { BookOpen, ChartColumn, Check, Link2, List } from 'lucide-react'
import logo from '../atlas.svg'
import { human } from './data'
import { Dashboard } from './Dashboard'
import { RouteLink } from './RouteLink'
import { defaults, useRoute, type View } from './store'
import type { Atlas, DashboardData } from './types'
import './base.css'

const RecordsPage = lazy(() => import('./Records'))
const RecordPanel = lazy(() => import('./Record').then((m) => ({ default: m.RecordPanel })))
const views = { dashboard: ChartColumn, records: List }
const repo = 'https://github.com/jfeiglin/agentic_cyberattacks'

function Header({ view }: { view: View }) {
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
        {(Object.keys(views) as View[]).map((key) => {
          const Icon = views[key]
          return (
            <RouteLink key={key} to={{ ...defaults, view: key }} aria-current={view === key ? 'page' : undefined}>
              <Icon />
              {human(key)}
            </RouteLink>
          )
        })}
      </nav>
      <div className="mast-links">
        <a href={repo + '/blob/main/METHODOLOGY.md'} aria-label="Method" target="_blank" rel="noreferrer">
          <BookOpen />
          <span>Method</span>
        </a>
        <button aria-label={copied ? 'Copied' : 'Copy link'} onClick={share} title="Copy link">
          {copied ? <Check /> : <Link2 />}
          {copied && <span role="status">Copied</span>}
        </button>
      </div>
    </header>
  )
}

async function load<T extends { version: number }>(file: string): Promise<T> {
  const response = await fetch('./' + file)
  if (!response.ok) throw new Error(file + ' unavailable')
  const data: T = await response.json()
  if (data.version !== 1) throw new Error('Unsupported data version')
  return data
}

function App({ dashboard }: { dashboard: DashboardData }) {
  const { view, record } = useRoute()
  const [atlas, setAtlas] = useState<Atlas>()
  const [failed, setFailed] = useState(false)
  // The full register is large. Fetch it only when a record or the list is opened.
  const needed = view === 'records' || !!record
  useEffect(() => {
    if (needed && !atlas && !failed)
      load<Atlas>('atlas.json')
        .then(setAtlas)
        .catch(() => setFailed(true))
  }, [needed, atlas, failed])
  useEffect(() => {
    document.title = (view === 'records' ? 'Records · ' : '') + 'AI Cyberattack Atlas'
  }, [view])
  const selected = record && atlas?.records.find((r) => r.id === record)
  const waiting = <div className="empty">{failed ? 'Records unavailable' : 'Loading records…'}</div>
  return (
    <>
      <Header view={view} />
      {view === 'dashboard' ? (
        <Dashboard data={dashboard} />
      ) : atlas ? (
        <Suspense fallback={waiting}>
          <RecordsPage atlas={atlas} findings={dashboard.findings} />
        </Suspense>
      ) : (
        waiting
      )}
      {view === 'dashboard' && record && !atlas && (
        <div className="toast" role="status">
          {failed ? 'Record unavailable' : 'Loading record…'}
        </div>
      )}
      {selected && (
        <Suspense>
          <RecordPanel key={record} row={selected} atlas={atlas!} />
        </Suspense>
      )}
    </>
  )
}

const Failure = () => (
  <div className="empty">
    Atlas unavailable · <a href={repo}>Browse the register on GitHub</a>
  </div>
)
class Boundary extends Component<{ children: ReactNode }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? <Failure /> : this.props.children
  }
}

const root = createRoot(document.getElementById('root')!)
root.render(<div className="empty">Loading atlas…</div>)
load<DashboardData>('dashboard.json')
  .then((dashboard) =>
    root.render(
      <Boundary>
        <App dashboard={dashboard} />
      </Boundary>,
    ),
  )
  .catch(() => root.render(<Failure />))
