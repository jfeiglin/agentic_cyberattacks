import { useMemo } from 'react'
import { filterRows, makeIndex } from './data'
import { Filters } from './Filters'
import SearchPage from './Search'
import { navigate, openRecord, useRoute } from './store'
import type { Atlas, DashboardData } from './types'

export default function Records({ atlas, findings }: { atlas: Atlas; findings: DashboardData['findings'] }) {
  const { filters, from, to, date, q, mode, finding } = useRoute()
  const getIndex = useMemo(() => {
    let index: ReturnType<typeof makeIndex>
    return () => (index ??= makeIndex(atlas))
  }, [atlas])
  const selected = finding ? findings[finding] : undefined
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
    const matches = filterRows(atlas.records, filters, { from, to, date }, ids)
    if (!finding) return matches
    const counted = new Set(selected?.records)
    return matches.filter((r) => counted.has(r.id))
  }, [atlas, filters, from, to, date, getIndex, q, finding, selected])
  return (
    <>
      <Filters atlas={atlas} finding={selected} />
      <main>
        <SearchPage
          atlas={atlas}
          rows={rows}
          openRecord={openRecord}
          mode={mode}
          setMode={(mode) => navigate({ mode })}
          query={q}
          setQuery={(q) => navigate({ q }, true)}
        />
      </main>
    </>
  )
}
