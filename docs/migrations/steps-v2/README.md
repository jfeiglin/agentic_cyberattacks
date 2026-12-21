# Incident schema v2 migration

This is a structural conversion of [`82e0052`](https://github.com/jfeiglin/agentic_cyberattacks/commit/82e0052a0502448f3f1d980b47f0cb6e05d4cb82).
Each entry in the old top-level `techniques` list became one entry in `steps`. The old technique ID moved to
`steps[].techniques`. Order, repeated observations, performers, notes and ordered citations were preserved.
The incident schema defaults to version 2. The canonical writer omits defaults, so files without actions
needed no change.

## Reconciliation

The ledgers below record each incident's root operation and the one-based position of each original entry.
The migration assigned `step-001` to the first entry, `step-002` to the second, and so on within each record.
A blank position and ID mark a record with no original mappings. Each operation and its children are in one batch.
These are historical ledgers. Future edits keep the IDs stable even if the order changes.

| Ledger | Records | Operations | Records changed | Steps |
|---|---:|---:|---:|---:|
| [01](01.csv) | 85 | 53 | 73 | 444 |
| [02](02.csv) | 85 | 55 | 75 | 396 |
| [03](03.csv) | 84 | 57 | 76 | 558 |
| [04](04.csv) | 85 | 58 | 68 | 439 |
| [05](05.csv) | 84 | 59 | 74 | 548 |
| [06](06.csv) | 84 | 58 | 76 | 479 |
| [07](07.csv) | 84 | 59 | 75 | 503 |
| [08](08.csv) | 84 | 59 | 72 | 497 |
| [09](09.csv) | 84 | 59 | 74 | 504 |
| [10](10.csv) | 85 | 59 | 68 | 447 |
| [11](11.csv) | 84 | 59 | 71 | 502 |
| [12](12.csv) | 84 | 59 | 70 | 497 |
| **Total** | **1,012** | **694** | **872** | **5,814** |

- The 140 records with no mappings are byte-identical. All 300 safeguard assessments and all incident outcomes are unchanged.
- There were 5,714 Enterprise ATT&CK mappings and 100 ATLAS mappings, covering 405 distinct technique IDs.
  Six record and technique pairs had repeated entries. The migration retained every occurrence.
- Performer counts remain 2,449 AI, 173 human, 228 both and 2,964 unknown. The migration assigned no step
  outcomes, review dates, primary tactics, duplicate links, models or harnesses. It made no new judgments.
- Three original entries lack step citations. They are `C538/step-002`, `C616/step-002` and `C753/step-001`.
  In C669, steps 002 and 026 cite comparison source S1436 alongside primary S987. All 6,697 citation links
  resolve to sources listed on their incident. Revisit these five steps in the evidence review.

## Reproduce the conversion

From a checkout of this migration with the base commit available, run the following in the repository root.
The temporary directory keeps the original snapshot separate from the working data.

```sh
scratch=$(mktemp -d)
git archive 82e0052a0502448f3f1d980b47f0cb6e05d4cb82 data/incidents | tar -x -C "$scratch"
uv run python -m acr.migrate.steps_v2 --data-dir "$scratch/data" --write
uv run python -m acr.migrate.steps_v2 --data-dir "$scratch/data" --check
git diff --no-index -- "$scratch/data/incidents" data/incidents
```

At the migration commit, the second command that runs the migrator should report zero pending upgrades
and the diff should be empty. Later evidence updates can produce intentional differences.

For a subset, append incident IDs after `--check` or `--write`. Without `--data-dir` the tool reads the
repository's data. Check mode exits 0 when current, 1 if conversion is pending and 2 on invalid input.
Write mode validates the selection and checks the serialized conversion against each original before
writing. It leaves existing v2 steps intact. Run `uv run acr validate` on the complete register to check
cross-record references, formatting and the other entity types.

## Using the exports

`incident_steps` contains one row per recorded step, including steps without a mapping. Its `step_index`
gives the current order. The export renders an omitted result as `unknown`. Look at `checked` to distinguish
a reviewed unknown from an unreviewed step. The existing `incident_techniques` table has one row per mapping
and gains a local `step_id`. A quantity can identify its step with the same key.

```sql
SELECT s.incident, s.step_id, s.outcome, COUNT(t.technique) AS mappings
FROM incident_steps AS s
LEFT JOIN incident_techniques AS t USING (incident, step_id)
GROUP BY s.incident, s.step_id, s.step_index, s.outcome
ORDER BY s.incident, s.step_index;
```

These are observations per record. The migration does not establish how many distinct actions took place
across campaigns and their children. See the [counting rules](../../../METHODOLOGY.md#steps-and-outcomes)
before combining records.
