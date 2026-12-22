import { useEffect, useMemo, useRef } from 'react'
import {
  flexRender,
  getCoreRowModel,
  getExpandedRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type Row,
  type Table,
} from '@tanstack/react-table'
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronsLeft,
  ChevronsRight,
  Columns3,
  Download,
  ExternalLink,
  Search as SearchIcon,
  SearchX,
  Waypoints,
  X,
} from 'lucide-react'
import { number } from './data'
import type { Atlas, Incident, ViewProps } from './types'
import {
  formatDisclosure,
  linkedNames,
  primarySource,
  recordsCSV,
  searchRows,
  type SearchMode,
  type SearchRow,
} from './searchTable'
import './search.css'

type SearchProps = ViewProps & {
  query: string
  setQuery: (query: string) => void
  mode: SearchMode
  setMode: (mode: SearchMode) => void
}

const defaultOrder = [{ id: 'disclosed', desc: true }]
const hiddenColumns = {
  actor: false,
  origins: false,
  sectors: false,
  autonomy: false,
  models: false,
  harnesses: false,
  victims: false,
}

const shortRoles: Record<string, string> = {
  ai_use_stated_unspecified: 'AI use unspecified',
  runtime_model_malware: 'Model-assisted malware',
  manipulated_victim_agent: 'Manipulated victim agent',
}

function TitleCell({
  row,
  labels,
  openRecord,
}: {
  row: Row<SearchRow>
  labels: Atlas['labels']
  openRecord: ViewProps['openRecord']
}) {
  const { record, members, matched, total } = row.original
  const count = total === members.length ? `${total} records` : `${members.length} of ${total} matched`
  return (
    <div className="search-name" style={{ paddingInlineStart: row.depth * 16 }}>
      {row.getCanExpand() && (
        <button
          className="search-icon search-expand"
          aria-label={`${row.getIsExpanded() ? 'Collapse' : 'Expand'} ${record.id}`}
          aria-expanded={row.getIsExpanded()}
          onClick={row.getToggleExpandedHandler()}
        >
          {row.getIsExpanded() ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </button>
      )}
      <div className="search-heading">
        <button className="search-title" title={record.title} onClick={() => openRecord(record.id)}>
          {record.title}
        </button>
        <div className="search-meta">
          <span className="search-id">{record.id}</span>
          <span>{labels.kind[record.kind] ?? record.kind}</span>
          {!matched && <span className="search-context">Context</span>}
          {row.getCanExpand() ? (
            <button
              aria-expanded={row.getIsExpanded()}
              className="search-count"
              onClick={row.getToggleExpandedHandler()}
            >
              {count}
            </button>
          ) : (
            total > 1 && <span>{count}</span>
          )}
          {!row.depth && record.parent && <span>In {record.operation}</span>}
        </div>
      </div>
    </div>
  )
}

function sourceInfo(atlas: Atlas, record: Incident) {
  const source = primarySource(atlas, record)
  if (!source || !/^https?:\/\//i.test(source.url) || !URL.canParse(source.url)) return
  const domain = new URL(source.url).hostname.replace(/^www\./, '')
  return { ...source, domain }
}

function makeColumns(
  atlas: Atlas,
  mode: SearchMode,
  openRecord: ViewProps['openRecord'],
  openNetwork: ViewProps['openNetwork'],
): ColumnDef<SearchRow>[] {
  const { labels, countries, iso2 } = atlas

  // Aggregate only the values of matching records. Keep full labels for sorting and tooltips.
  function list(
    id: string,
    header: string,
    values: (record: Incident) => string[],
    size = 175,
  ): ColumnDef<SearchRow> {
    const names = (row: SearchRow) => Array.from(new Set(row.members.flatMap(values)))
    const isLocation = id === 'countries' || id === 'origins'
    const label = (value: string) => (isLocation ? countries[value] : labels[id]?.[value]) ?? value
    return {
      id,
      header,
      size,
      accessorFn: (row) => names(row).map(label).join(', ') || undefined,
      cell: ({ row, getValue }) => {
        const items = names(row.original)
        const first = items[0]
        if (!first) return <span className="search-unknown">Unknown</span>
        const country = isLocation && iso2[first]?.toLowerCase()
        return (
          <span className="search-list" title={String(getValue())}>
            {country && <img src={`./flags/${country}.svg`} alt="" width={20} height={15} />}
            {id === 'role' ? (
              <span className="search-role" data-role={first}>
                {shortRoles[first] ?? label(first)}
              </span>
            ) : (
              <span className="search-truncate">{label(first)}</span>
            )}
            {items.length > 1 && <span className="search-more">+{items.length - 1}</span>}
          </span>
        )
      },
    }
  }

  return [
    {
      id: 'title',
      header: mode === 'operations' ? 'Operation' : 'Record',
      enableHiding: false,
      accessorFn: (row) => row.record.title,
      cell: ({ row }) => <TitleCell row={row} labels={labels} openRecord={openRecord} />,
    },
    list('role', 'AI role', (record) => [record.role], 194),
    list('countries', 'Victim country', (record) => record.countries, 152),
    {
      id: 'disclosed',
      header: mode === 'operations' ? 'Last disclosed' : 'Disclosed',
      size: 136,
      accessorFn: (row) => row.latest.disclosed,
      sortingFn: 'basic',
      sortDescFirst: true,
      cell: ({ row }) => {
        const { latest } = row.original
        return (
          <time dateTime={latest.disclosed} title={`Latest disclosure · ${latest.id}`}>
            {formatDisclosure(latest.disclosed)}
          </time>
        )
      },
    },
    {
      id: 'source',
      header: 'Source',
      size: 144,
      accessorFn: (row) => sourceInfo(atlas, row.latest)?.domain,
      cell: ({ row }) => {
        const { latest } = row.original
        const source = sourceInfo(atlas, latest)
        if (!source) return <span className="search-unknown">Unknown</span>
        return (
          <a
            className="search-source"
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            title={`${latest.id} · ${source.title}`}
            aria-label={`Open source for ${latest.id}, ${source.title}`}
          >
            <span className="search-truncate">{source.domain}</span>
            <ExternalLink size={13} />
          </a>
        )
      },
    },
    list('sectors', 'Victim sector', (record) => record.sectors.map((sector) => labels.sector[sector] ?? sector)),
    list('victims', 'Victim', (record) => record.victims),
    list('actor', 'Actor', (record) => (record.actor ? [record.actor] : linkedNames(atlas, record, 'actor'))),
    list('origins', 'Attacker origin', (record) => record.origins),
    list('autonomy', 'Autonomy', (record) => [record.autonomy]),
    list('models', 'Model', (record) => linkedNames(atlas, record, 'model'), 210),
    list('harnesses', 'Harness', (record) => linkedNames(atlas, record, 'harness'), 210),
    {
      id: 'network',
      header: '',
      size: 48,
      enableHiding: false,
      cell: ({ row }) => {
        const { record, matched, latest } = row.original
        const id = matched ? record.id : latest.id
        return (
          <button
            className="search-icon search-network"
            aria-label={`Show ${id} in network`}
            title="Show in network"
            onClick={() => openNetwork(id)}
          >
            <Waypoints size={17} />
          </button>
        )
      },
    },
  ]
}

function ColumnMenu({ table }: { table: Table<SearchRow> }) {
  const menu = useRef<HTMLDetailsElement>(null)
  useEffect(() => {
    function close(event: Event) {
      if (!menu.current?.contains(event.target as Node)) menu.current?.removeAttribute('open')
    }
    document.addEventListener('pointerdown', close)
    document.addEventListener('focusin', close)
    return () => {
      document.removeEventListener('pointerdown', close)
      document.removeEventListener('focusin', close)
    }
  }, [])
  return (
    <details
      className="search-columns"
      ref={menu}
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          event.currentTarget.open = false
          event.currentTarget.querySelector('summary')?.focus()
        }
      }}
    >
      <summary className="search-action" aria-label="Columns" title="Choose columns">
        <Columns3 size={16} />
        <span>Columns</span>
        <ChevronDown size={14} />
      </summary>
      <div className="search-options">
        {table
          .getAllLeafColumns()
          .filter((column) => column.getCanHide())
          .map((column) => (
            <label key={column.id}>
              <input
                type="checkbox"
                checked={column.getIsVisible()}
                onChange={() => {
                  if (column.getIsSorted()) table.setSorting([{ id: 'title', desc: false }])
                  column.toggleVisibility()
                }}
              />
              {String(column.columnDef.header)}
            </label>
          ))}
        <button
          onClick={() => {
            table.resetColumnVisibility()
            table.resetSorting()
          }}
        >
          Reset columns
        </button>
      </div>
    </details>
  )
}

function Pagination({ table, mode }: { table: Table<SearchRow>; mode: SearchMode }) {
  const { pageIndex, pageSize } = table.getState().pagination
  const total = table.getRowCount()
  const start = pageIndex * pageSize
  const pageCount = table.getPageCount()
  return (
    <footer className="search-pagination">
      <span aria-live="polite">
        {total > pageSize && `${number(start + 1)}–${number(Math.min(start + pageSize, total))} of `}
        {number(total)} {total === 1 ? mode.slice(0, -1) : mode}
      </span>
      <select
        value={pageSize}
        aria-label="Results per page"
        onChange={(event) => table.setPageSize(Number(event.target.value))}
      >
        {[10, 25, 50, 100].map((size) => (
          <option key={size} value={size}>
            {size} per page
          </option>
        ))}
      </select>
      <nav aria-label="Search pages">
        <button
          className="search-icon search-leap"
          aria-label="First page"
          disabled={!table.getCanPreviousPage()}
          onClick={() => table.firstPage()}
        >
          <ChevronsLeft size={17} />
        </button>
        <button
          className="search-icon"
          aria-label="Previous page"
          disabled={!table.getCanPreviousPage()}
          onClick={() => table.previousPage()}
        >
          <ChevronLeft size={17} />
        </button>
        {!!pageCount && (
          <span>
            Page {pageIndex + 1} of {pageCount}
          </span>
        )}
        <button
          className="search-icon"
          aria-label="Next page"
          disabled={!table.getCanNextPage()}
          onClick={() => table.nextPage()}
        >
          <ChevronRight size={17} />
        </button>
        <button
          className="search-icon search-leap"
          aria-label="Last page"
          disabled={!table.getCanNextPage()}
          onClick={() => table.lastPage()}
        >
          <ChevronsRight size={17} />
        </button>
      </nav>
    </footer>
  )
}

function downloadCSV(atlas: Atlas, table: Table<SearchRow>) {
  // Use the entire filtered hierarchy, independent of expansion and pagination.
  const matches = table.getSortedRowModel().flatRows.filter((row) => row.original.matched)
  const csv = recordsCSV(
    atlas,
    matches.map((row) => row.original.record),
  )
  const url = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `cyberattack-records-${atlas.date}.csv`
  anchor.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export default function Search({
  atlas,
  rows,
  openRecord,
  openNetwork,
  query,
  setQuery,
  mode,
  setMode,
}: SearchProps) {
  const input = useRef<HTMLInputElement>(null)
  const scroll = useRef<HTMLDivElement>(null)
  const results = useMemo(() => searchRows(atlas.records, rows, mode), [atlas.records, rows, mode])
  const columns = useMemo(
    () => makeColumns(atlas, mode, openRecord, openNetwork),
    [atlas, mode, openRecord, openNetwork],
  )
  const table = useReactTable({
    data: results.data,
    columns,
    defaultColumn: { sortUndefined: 'last', sortingFn: 'text', sortDescFirst: false },
    getRowId: (item) => item.record.id,
    getSubRows: (item) => item.children,
    getCoreRowModel: getCoreRowModel(),
    getExpandedRowModel: getExpandedRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    enableMultiSort: false,
    enableSortingRemoval: false,
    paginateExpandedRows: false,
    initialState: {
      expanded: results.expanded,
      sorting: defaultOrder,
      columnVisibility: hiddenColumns,
      pagination: { pageIndex: 0, pageSize: 25 },
    },
  })

  const { sorting, pagination } = table.getState()
  useEffect(() => {
    table.setExpanded(results.expanded)
  }, [table, results])
  useEffect(() => {
    if (scroll.current) scroll.current.scrollTop = 0
  }, [results, sorting, pagination])

  const visible = table.getVisibleLeafColumns()
  const width = visible.reduce((sum, col) => sum + (col.id === 'title' ? 290 : col.getSize()), 0)
  const clear = () => {
    setQuery('')
    input.current?.focus()
  }

  return (
    <section className="search-view" aria-label="Search register">
      <div className="search-bar">
        <div className="search-field">
          <SearchIcon size={18} />
          <input
            type="search"
            aria-label="Search records"
            placeholder="Search records…"
            ref={input}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Escape') clear()
            }}
          />
          {query && (
            <button className="search-icon" aria-label="Clear search" onClick={clear}>
              <X size={16} />
            </button>
          )}
        </div>
        <div className="search-modes" role="group" aria-label="Group results">
          <button aria-pressed={mode === 'operations'} onClick={() => setMode('operations')}>
            Operations <span>{number(results.operations)}</span>
          </button>
          <button aria-pressed={mode === 'records'} onClick={() => setMode('records')}>
            Records <span>{number(rows.length)}</span>
          </button>
        </div>
        <ColumnMenu table={table} />
        <button
          className="search-action search-export"
          aria-label="Export CSV"
          disabled={!rows.length}
          title={`Download all ${rows.length} matching records as CSV`}
          onClick={() => downloadCSV(atlas, table)}
        >
          <Download size={16} />
          <span>Export CSV</span>
        </button>
        <select
          className="search-mobile-sort"
          aria-label="Sort results"
          value={sorting[0].id + (sorting[0].desc ? '-desc' : '-asc')}
          onChange={(event) => {
            const [id, order] = event.target.value.split('-')
            table.setSorting([{ id, desc: order === 'desc' }])
          }}
        >
          {visible
            .filter((col) => col.getCanSort())
            .flatMap((col) =>
              ['asc', 'desc'].map((order) => (
                <option key={col.id + order} value={col.id + '-' + order}>
                  {order === 'asc' ? '↑' : '↓'} {col.id === 'disclosed' ? 'Date' : String(col.columnDef.header)}
                </option>
              )),
            )}
        </select>
      </div>
      <div className="search-panel">
        <div ref={scroll} className="search-scroll">
          <table className="search-table" aria-label="Search results" style={{ minWidth: width }}>
            <colgroup>
              {visible.map((col) => (
                <col key={col.id} style={{ width: col.id === 'title' ? undefined : col.getSize() }} />
              ))}
            </colgroup>
            <thead>
              {table.getHeaderGroups().map((group) => (
                <tr key={group.id}>
                  {group.headers.map(({ id, column }) => {
                    const order = column.getIsSorted()
                    const Icon = order === 'asc' ? ArrowUp : order === 'desc' ? ArrowDown : ArrowUpDown
                    return (
                      <th
                        key={id}
                        scope="col"
                        aria-sort={order ? (order === 'asc' ? 'ascending' : 'descending') : undefined}
                      >
                        {column.getCanSort() && (
                          <button onClick={column.getToggleSortingHandler()}>
                            {String(column.columnDef.header)} <Icon size={13} />
                          </button>
                        )}
                      </th>
                    )
                  })}
                </tr>
              ))}
            </thead>
            <tbody>
              {table.getRowModel().rows.map((row) => (
                <tr
                  key={row.id}
                  data-child={row.depth > 0 || undefined}
                  data-context={!row.original.matched || undefined}
                  onClick={(event) => {
                    if ((event.target as Element).closest('a,button') || window.getSelection()?.toString()) return
                    openRecord(row.id)
                  }}
                >
                  {row.getVisibleCells().map((cell) => (
                    <td
                      key={cell.id}
                      data-column={cell.column.id}
                      data-extra={
                        cell.column.id in hiddenColumns ? String(cell.column.columnDef.header) : undefined
                      }
                    >
                      {(row.original.matched || !row.getIsExpanded() || !cell.column.getCanHide()) &&
                        flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          {!rows.length && (
            <div className="search-empty">
              <SearchX size={28} />
              <strong>No matching records</strong>
              {query && <button onClick={clear}>Clear search</button>}
            </div>
          )}
        </div>
        <Pagination table={table} mode={mode} />
      </div>
    </section>
  )
}
