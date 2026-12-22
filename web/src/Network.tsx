import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowLeft,
  ArrowUpRight,
  ChevronRight,
  CircleMinus,
  CirclePlus,
  Crosshair,
  ExternalLink,
  FileSearch,
  Maximize2,
  Network as NetworkIcon,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import type { Atlas, ViewProps } from './types'
import {
  buildGraph,
  chooseFocus,
  filterGraph,
  findNodes,
  initialFilters,
  neighborhood,
  nodeTypes,
  pageSize,
  relations,
  statuses,
  type Graph,
  type GraphEdge,
  type GraphFilters,
  type GraphNode,
  type NodeType,
} from './graph'
import { NetworkCanvas, nodeColors } from './NetworkCanvas'
import { navigate, useRoute } from './store'
import './network.css'

type NetworkProps = ViewProps & { focus: string }
type Select = (id: string) => void

function Dot({ type }: { type: NodeType }) {
  return <i className="network-dot" style={{ backgroundColor: nodeColors[type] }} aria-hidden="true" />
}

function NodeName({ node }: { node: GraphNode }) {
  return (
    <>
      <Dot type={node.type} />
      <span>
        {node.record && <b>{node.id} </b>}
        {node.name}
      </span>
    </>
  )
}

function Finder({ graph, focus }: { graph: Graph; focus: Select }) {
  const [value, setValue] = useState('')
  const [index, setIndex] = useState(0)
  const [open, setOpen] = useState(false)
  const list = useRef<HTMLDivElement>(null)
  const results = useMemo(() => findNodes(graph.nodes, value), [graph, value])
  const expanded = open && Boolean(value.trim())
  const active = Math.min(index, results.length - 1)

  function choose(node: GraphNode) {
    focus(node.id)
    setValue('')
    setOpen(false)
    setIndex(0)
  }

  useEffect(() => {
    list.current?.children[active]?.scrollIntoView({ block: 'nearest' })
  }, [active])

  return (
    <div className="network-finder network-float">
      <Search size={16} aria-hidden="true" />
      <input
        type="search"
        placeholder="Find a record or entity"
        aria-label="Find a record or entity"
        role="combobox"
        aria-expanded={expanded}
        aria-autocomplete="list"
        aria-controls="network-results"
        aria-activedescendant={expanded && results.length ? 'network-hit-' + active : undefined}
        value={value}
        onChange={(event) => {
          setValue(event.target.value)
          setOpen(true)
          setIndex(0)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={(event) => {
          if (event.key === 'Escape') setOpen(false)
          if (event.key === 'Enter' && expanded && results[active]) choose(results[active])
          if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            event.preventDefault()
            setOpen(true)
            setIndex(Math.max(0, Math.min(active + (event.key === 'ArrowDown' ? 1 : -1), results.length - 1)))
          }
        }}
      />
      {expanded && (
        <div className="network-results network-float" id="network-results" ref={list} role="listbox">
          {results.map((node, i) => (
            <button
              role="option"
              tabIndex={-1}
              id={'network-hit-' + i}
              key={node.id}
              aria-selected={i === active}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => choose(node)}
            >
              <NodeName node={node} />
              <small>{nodeTypes[node.type]}</small>
            </button>
          ))}
          {!results.length && <p>No matches in these records</p>}
        </div>
      )}
    </div>
  )
}

function toggle<T>(values: T[], value: T) {
  return values.includes(value) ? values.filter((v) => v !== value) : [...values, value]
}

function Display({
  graph,
  filters,
  set,
}: {
  graph: Graph
  filters: GraphFilters
  set: (filters: GraphFilters) => void
}) {
  const [open, setOpen] = useState(false)
  const panel = useRef<HTMLDivElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  const available = useMemo(() => new Set(graph.edges.map((e) => e.relation)), [graph])
  const { hiddenNodes, hiddenRelations, reportedOnly } = filters
  const count = hiddenNodes.length + hiddenRelations.length
  useEffect(() => {
    if (!open) return
    function outside(event: PointerEvent) {
      if (!panel.current?.contains(event.target as Node)) setOpen(false)
    }
    document.addEventListener('pointerdown', outside)
    return () => document.removeEventListener('pointerdown', outside)
  }, [open])

  return (
    <>
      <div
        className="network-display"
        ref={panel}
        onKeyDown={(event) => {
          if (event.key === 'Escape') {
            setOpen(false)
            button.current?.focus()
          }
        }}
      >
        <button
          className="network-float network-display-button"
          ref={button}
          aria-label="Display"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <SlidersHorizontal size={15} />
          <span>Display</span>
          {count > 0 && <b>{count}</b>}
        </button>
        {open && (
          <div className="network-options network-float">
            <div className="network-row">
              <strong>Display</strong>
              <button onClick={() => set(initialFilters)}>Reset</button>
              <button
                onClick={() => {
                  setOpen(false)
                  button.current?.focus()
                }}
                aria-label="Close display settings"
              >
                <X size={16} />
              </button>
            </div>
            <fieldset>
              <legend>Node types</legend>
              {(Object.keys(nodeTypes) as NodeType[]).map((type) => (
                <label key={type}>
                  <input
                    type="checkbox"
                    checked={!hiddenNodes.includes(type)}
                    onChange={() => set({ ...filters, hiddenNodes: toggle(hiddenNodes, type) })}
                  />
                  <Dot type={type} />
                  {nodeTypes[type]}
                </label>
              ))}
            </fieldset>

            <fieldset>
              <legend>Edge types</legend>
              {[...available].map((key) => (
                <label key={key}>
                  <input
                    type="checkbox"
                    checked={!hiddenRelations.includes(key)}
                    onChange={() => set({ ...filters, hiddenRelations: toggle(hiddenRelations, key) })}
                  />
                  {relations[key] ?? key}
                </label>
              ))}
            </fieldset>
          </div>
        )}
      </div>
      <button
        className="network-switch network-float"
        role="switch"
        aria-checked={reportedOnly}
        onClick={() => set({ ...filters, reportedOnly: !reportedOnly })}
      >
        <span aria-hidden="true" />
        Reported only
      </button>
    </>
  )
}

function EdgeStatus({ edge, from }: { edge: GraphEdge; from?: string }) {
  const reverse: Record<string, string> = {
    parent: 'Parent of',
    downstream_of: 'Upstream of',
    follow_up_of: 'Followed by',
  }
  const relation = (edge.target === from && reverse[edge.relation]) || relations[edge.relation]
  return (
    <span className="network-edge-status">
      <i className={'network-line ' + edge.status} aria-hidden="true" />
      {from && edge.status === 'linked' ? relation : statuses[edge.status]}
    </span>
  )
}

function EvidencePanel({
  edge,
  graph,
  atlas,
  select,
  back,
  openRecord,
}: {
  edge: GraphEdge
  graph: Graph
  atlas: Atlas
  select: Select
  back: () => void
  openRecord: Select
}) {
  return (
    <>
      <div className="network-section">
        <button className="network-back" onClick={back}>
          <ArrowLeft size={15} /> Back to node
        </button>
        <h2>{relations[edge.relation] ?? edge.relation}</h2>
        <EdgeStatus edge={edge} />
        <div className="network-endpoints">
          {[edge.source, edge.target].map((id) => (
            <button key={id} onClick={() => select(id)}>
              <NodeName node={graph.nodes.get(id)!} />
              <ChevronRight size={15} />
            </button>
          ))}
        </div>
      </div>
      <div className="network-section">
        <h3>Evidence</h3>
        {edge.evidence.map((detail, i) => {
          const facts = [
            detail.role,
            detail.alternative && detail.status,
            detail.source_confidence,
            detail.confidence && detail.confidence + ' confidence',
            detail.basis,
          ].filter(Boolean)
          return (
            <div className="network-evidence" key={i}>
              <button className="network-text-button" onClick={() => openRecord(detail.record)}>
                Open {detail.record} <ArrowUpRight size={14} />
              </button>
              {!!facts.length && <p className="network-facts">{facts.join(' · ').replaceAll('_', ' ')}</p>}
              {detail.note && <p>{detail.note}</p>}
              {detail.sources.map((id) => {
                const source = atlas.sources[id]
                return (
                  source &&
                  /^https?:\/\//i.test(source.url) && (
                    <a key={id} href={source.url} target="_blank" rel="noopener noreferrer">
                      <ExternalLink size={14} /> {id} · {source.title}
                    </a>
                  )
                )
              })}
            </div>
          )
        })}
      </div>
    </>
  )
}

function Explorer({
  graph,
  root,
  atlas,
  openRecord,
  openNetwork,
  focus,
  filters,
  setFilters,
}: NetworkProps & {
  graph: Graph
  root: string
  filters: GraphFilters
  setFilters: (value: GraphFilters) => void
}) {
  const expand = useRoute((state) => state.expand)
  const limits = useMemo(() => {
    const result = { [root]: pageSize }
    for (const pair of expand.split(',')) {
      const [id, count] = pair.split('=')
      if (graph.nodes.has(id) && /^\d{1,4}$/.test(count)) result[id] = Number(count)
    }
    return result
  }, [expand, graph, root])
  const selected = useRoute((state) => state.node) || root
  const select = useCallback((id: string) => navigate({ node: id === root ? '' : id }, true), [root])
  const [previous, setPrevious] = useState(root)
  const sidebar = useRef<HTMLElement>(null)
  const links = useMemo(() => filterGraph(graph, root, filters), [graph, root, filters])
  const visible = useMemo(() => neighborhood(links, root, limits), [links, root, limits])
  const edge = visible.edges.find((link) => link.id === selected)
  const node = graph.nodes.get(visible.nodes.has(selected) ? selected : root)!
  const active = edge?.id ?? node.id
  const neighbors = links.get(node.id)
  const total = neighbors?.size ?? 0
  const connections = [...(neighbors ?? [])].filter(([id]) => visible.nodes.has(id))
  const expanded = !!limits[node.id]
  const remaining = total - connections.length
  const record = node.record

  useEffect(() => {
    if (visible.nodes.has(active)) setPrevious(active)
    sidebar.current?.scrollTo({ top: 0 })
  }, [active, visible])

  function setLimit(count: number) {
    const next = { ...limits, [node.id]: count }
    const expand = Object.entries(next)
      .filter(([id, n]) => (id === root ? n !== pageSize : n !== 0))
      .map(([id, n]) => id + '=' + n)
      .join(',')
    navigate({ expand }, true)
  }

  function focusOn(id: string) {
    openNetwork(id)
  }

  return (
    <section className="network" aria-label="Relationship network">
      <div className="network-stage">
        <div className="network-tools">
          <Finder graph={graph} focus={focusOn} />
          <Display graph={graph} filters={filters} set={setFilters} />
        </div>
        <NetworkCanvas graph={graph} root={root} visible={visible} active={active} select={select} />
        <div className="network-legend network-float">
          <span>
            <i className="network-line reported" />
            Reported
          </span>
          <span>
            <i className="network-line inferred" />
            Inferred
          </span>
          <span>
            <i className="network-line possible" />
            Possible / candidate
          </span>
          <span>
            <i className="network-line linked" />
            Record link
          </span>
        </div>
      </div>
      <aside className="network-panel" aria-label="Network details" ref={sidebar}>
        <div className="network-overview">
          <button onClick={() => select(root)} title={'Select ' + graph.nodes.get(root)!.name}>
            <Crosshair size={15} /> {graph.nodes.get(root)!.record ? root : graph.nodes.get(root)!.name}
          </button>
          <span aria-live="polite">
            {visible.nodes.size} {visible.nodes.size === 1 ? 'node' : 'nodes'} · {visible.edges.length}{' '}
            {visible.edges.length === 1 ? 'edge' : 'edges'}
          </span>
        </div>
        {focus && focus !== root && <p className="network-notice">Focus filtered out</p>}
        {edge ? (
          <EvidencePanel
            {...{ graph, edge, select, atlas, openRecord }}
            back={() => select(visible.nodes.has(previous) ? previous : root)}
          />
        ) : (
          <>
            <div className="network-section">
              <div className="network-node-kind">
                <Dot type={node.type} />
                {nodeTypes[node.type]} {record && <b>{node.id}</b>}
                {record && <span>· {atlas.labels.kind[record.kind] ?? record.kind}</span>}
              </div>
              <h2 aria-live="polite">{node.name}</h2>
              {record?.summary && <p className="network-summary">{record.summary}</p>}
              {!!node.aliases.length && <p>Also known as {node.aliases.join(', ')}</p>}
              <div className="network-actions">
                {record && (
                  <button className="network-primary" onClick={() => openRecord(node.id)}>
                    Open record <ArrowUpRight size={15} />
                  </button>
                )}
                {node.id !== root && (
                  <button className="network-secondary" onClick={() => focusOn(node.id)}>
                    <Crosshair size={14} /> Focus here
                  </button>
                )}
              </div>
            </div>
            <div className="network-section network-connections">
              <div className="network-row">
                <h3>
                  Connections{' '}
                  <small>{connections.length === total ? total : connections.length + ' / ' + total}</small>
                </h3>
                {total > 0 && (expanded || remaining > 0) && (
                  <button className="network-text-button" onClick={() => setLimit(expanded ? 0 : pageSize)}>
                    {expanded ? (
                      <>
                        <CircleMinus size={14} /> Collapse
                      </>
                    ) : (
                      <>
                        <CirclePlus size={14} /> Expand
                      </>
                    )}
                  </button>
                )}
              </div>
              {expanded && remaining > 0 && (
                <button className="network-more" onClick={() => setLimit(limits[node.id] + pageSize)}>
                  <Maximize2 size={13} /> Show {Math.min(pageSize, remaining)} more
                </button>
              )}
              {!total && <p>No connections match these filters.</p>}
              {connections.map(([id, edges]) => {
                const other = graph.nodes.get(id)!
                return (
                  <div className="network-connection" key={id}>
                    <button className="network-neighbor" title={other.name} onClick={() => select(id)}>
                      <NodeName node={other} />
                      <small>{nodeTypes[other.type]}</small>
                    </button>
                    {edges.map((link) => (
                      <button
                        className="network-inspect"
                        key={link.id}
                        onClick={() => select(link.id)}
                        aria-label={'View evidence for ' + other.name + ' · ' + relations[link.relation]}
                        title={'View evidence · ' + relations[link.relation]}
                      >
                        <EdgeStatus edge={link} from={node.id} />
                        <FileSearch size={16} />
                      </button>
                    ))}
                  </div>
                )
              })}
            </div>
          </>
        )}
      </aside>
    </section>
  )
}

export default function Network(props: NetworkProps) {
  const { atlas, rows, focus } = props
  const { hide, omit, reported } = useRoute()
  const filters = useMemo(
    () => ({
      hiddenNodes: (Object.keys(nodeTypes) as NodeType[]).filter((id) => hide.split(',').includes(id)),
      hiddenRelations: omit.split(',').filter(Boolean),
      reportedOnly: reported === '1',
    }),
    [hide, omit, reported],
  )
  function setFilters(value: GraphFilters) {
    navigate({
      hide: value.hiddenNodes.join(','),
      omit: value.hiddenRelations.join(','),
      reported: value.reportedOnly ? '1' : '',
      node: '',
    })
  }
  const graph = useMemo(() => buildGraph(rows, atlas.entities), [rows, atlas])
  const root = chooseFocus(graph, focus)
  if (!root)
    return (
      <div className="network-empty" role="status">
        <NetworkIcon size={24} /> No records match these filters.
      </div>
    )
  return <Explorer key={root} graph={graph} root={root} filters={filters} setFilters={setFilters} {...props} />
}
