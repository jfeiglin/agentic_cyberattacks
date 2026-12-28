import { ArrowUpRight, X } from 'lucide-react'
import type { Atlas, Incident, Evidence } from './types'
import { openRecord } from './store'
import { human } from './data'
import { Modal } from './Modal'

function Badge({ claim }: { claim: Evidence }) {
  const label = claim.alternative ? 'Candidate' : claim.status
  return label ? (
    <span className="evidence-badge" title={claim.note} data-kind={label}>
      {human(label)}
    </span>
  ) : null
}

export function RecordPanel({ atlas, row }: { atlas: Atlas; row: Incident }) {
  const close = () => openRecord('')
  const countries = row.countries.map((id) => atlas.countries[id]).concat(row.regions)
  const tools = row.links.filter((l) => l.type === 'model' || l.type === 'harness')
  const related = [...row.related]
  if (row.parent) related.unshift({ record: row.parent, type: 'parent', sources: [] })
  for (const r of atlas.records) if (r.parent === row.id) related.push({ record: r.id, type: r.kind, sources: [] })
  const citations = new Map(row.sources.map((link) => [link.id, link]))
  for (const claim of [row.countryEvidence, row.originEvidence, ...row.links, ...row.related]) {
    for (const id of claim.sources) if (!citations.has(id)) citations.set(id, { id, role: 'supporting' })
  }
  const origin = row.role === 'unsanctioned_agent' ? 'Operator' : 'Origin'
  const activity =
    row.start === row.end
      ? row.start
      : row.start && row.end
        ? row.start + ' – ' + row.end
        : row.start
          ? 'Start · ' + row.start
          : row.end
            ? 'End · ' + row.end
            : ''
  return (
    <Modal label={row.id + ' details'} className="record-dialog" close={close}>
      <div className="modal-head">
        <span>
          {row.id} · {human(row.kind)}
        </span>
        <button className="icon-btn" onClick={close} aria-label="Close record">
          <X />
        </button>
      </div>
      <article>
        <h2>{row.title}</h2>
        <p>{row.summary}</p>
        <dl>
          {row.disclosed && (
            <>
              <dt>Disclosed</dt>
              <dd>{row.disclosed}</dd>
            </>
          )}
          {activity && (
            <>
              <dt>Activity</dt>
              <dd>{activity}</dd>
            </>
          )}
          {!!countries.length && (
            <>
              <dt>Location</dt>
              <dd>
                {countries.join(', ')} <Badge claim={row.countryEvidence} />
              </dd>
            </>
          )}
          {!!row.sectors.length && (
            <>
              <dt>Sector</dt>
              <dd>{row.sectors.map((s) => atlas.labels.sector[s] || human(s)).join(', ')}</dd>
            </>
          )}
          {row.actor && (
            <>
              <dt>Actor</dt>
              <dd>{row.actor}</dd>
            </>
          )}
          {!!row.origins.length && (
            <>
              <dt>{origin}</dt>
              <dd>
                {row.origins.map((id) => atlas.countries[id]).join(', ')} <Badge claim={row.originEvidence} />
              </dd>
            </>
          )}
          <dt>AI role</dt>
          <dd>
            {atlas.labels.role[row.role]}{' '}
            {row.aiInvolvementConfidence && (
              <span className="evidence-badge" data-kind={row.aiInvolvementConfidence}>
                {human(row.aiInvolvementConfidence)} confidence in AI involvement
              </span>
            )}
          </dd>
          {row.autonomy !== 'unknown' && (
            <>
              <dt>Autonomy</dt>
              <dd>{atlas.labels.autonomy[row.autonomy]}</dd>
            </>
          )}
          {tools.map((l, i) => (
            <div className="record-pair" key={i}>
              <dt>{l.type === 'model' ? 'Model' : 'Tool'}</dt>
              <dd>
                {atlas.entities[l.type][l.id]?.name || l.id} <Badge claim={l} />
              </dd>
            </div>
          ))}
        </dl>
        {row.outcome && (
          <>
            <h3>Outcome</h3>
            <p>{row.outcome}</p>
          </>
        )}
        {!!row.victims.length && (
          <details>
            <summary>Victims</summary>
            {row.victims.map((s, i) => (
              <p key={i}>{s}</p>
            ))}
          </details>
        )}
        <details>
          <summary>Evidence</summary>
          {[
            row.evidence,
            row.dateNote,
            row.countryEvidence.note,
            row.originEvidence.note,
            ...tools.map((t) => t.note),
          ]
            .filter(Boolean)
            .map((v, i) => (
              <p key={i}>{v}</p>
            ))}
        </details>
        {!!related.length && (
          <details>
            <summary>Related records ({related.length})</summary>
            {related.map((rel, i) => (
              <button className="record-related" key={i} onClick={() => openRecord(rel.record)} title={rel.note}>
                {rel.record} · {human(rel.type)}
                <span>{atlas.records.find((r) => r.id === rel.record)?.title}</span>
              </button>
            ))}
          </details>
        )}
        <h3>Sources</h3>
        {[...citations.values()].map(({ id, role, section }) => {
          const s = atlas.sources[id]
          return (
            s &&
            /^https?:\/\//i.test(s.url) && (
              <a key={id} className="record-source" href={s.url} target="_blank" rel="noreferrer" title={section}>
                <span>
                  {s.title}
                  <small>
                    {human(role)}
                    {s.published ? ' · ' + s.published : ''}
                  </small>
                </span>
                <ArrowUpRight size={15} />
              </a>
            )
          )
        })}
      </article>
    </Modal>
  )
}
