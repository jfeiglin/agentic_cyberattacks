export type EntityType = 'actor' | 'org' | 'model' | 'harness'
export type Entity = { name: string; aliases: string[]; family?: string }
export type Evidence = {
  status?: string
  confidence?: string
  source_confidence?: string
  note?: string
  sources: string[]
  alternative?: boolean
  basis?: string
}
export type Link = Evidence & { type: EntityType; id: string; role?: string }
export type Incident = {
  id: string
  title: string
  kind: string
  operation: string
  parent?: string
  summary: string
  outcome: string
  outcomes: string[]
  disclosed?: string
  start?: string
  end?: string
  dateNote?: string
  role: string
  aiInvolvementConfidence?: 'low' | 'medium' | 'high'
  autonomy: string
  evidence: string
  countries: string[]
  origins: string[]
  regions: string[]
  countryEvidence: Evidence
  originEvidence: Evidence
  sectors: string[]
  actor?: string
  victims: string[]
  links: Link[]
  related: { type: string; record: string; note?: string; sources: string[] }[]
  sources: { id: string; role: string; section?: string }[]
}
export type Atlas = {
  version: 1
  commit: string
  date: string
  records: Incident[]
  entities: Record<EntityType, Record<string, Entity>>
  sources: Record<string, { title: string; url: string; published?: string }>
  countries: Record<string, string>
  iso2: Record<string, string>
  labels: Record<string, Record<string, string>>
}
export type Shape = { id: string; path: string; x: number; y: number; small: boolean }
export type World = { width: number; height: number; shapes: Shape[] }

export type ViewProps = {
  atlas: Atlas
  rows: Incident[]
  openRecord: (id: string) => void
}

export type Finding = { group: string; label: string; count: number; records: string[] }
export type Text = (string | { finding: string })[]
export type Month = { month: string; partial: boolean; total: string; highlight: string; other: string }
export type Layer = { id: string; label: string; answer: Text; note: Text; places: string[] }
type PanelBase = { title: string; answer?: Text; note?: Text }
export type Panel = PanelBase &
  (
    | { kind: 'months'; highlight: string; months: Month[] }
    | { kind: 'bars'; bars: string[]; of?: string }
    | { kind: 'map'; layers: Layer[] }
    | { kind: 'cases'; cases: { id: string; title: string; disclosed?: string }[] }
  )
export type Section = { id: string; question: string; answer: Text; panels: Panel[] }
export type DashboardData = {
  version: 1
  commit: string
  date: string
  countries: number
  iso2: Record<string, string>
  sections: Section[]
  findings: Record<string, Finding>
}
