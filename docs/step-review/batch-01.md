# Step review • Batch 01

This first batch covers **625 of the 5,814 original observations** on [`fa42427`](https://github.com/jfeiglin/agentic_cyberattacks/commit/fa42427665ba75e430b3dacc4994fc0a59f62cc5). The [full review](README.md) accounts for the other 5,189. The batch includes 22 whole operations and all 84 records under them. Of those, 81 have steps. The three records with no steps remain empty.

The selection combines [calibration cases](decisions.md#calibration-before-batch-01), their operation families and the three missing citations from the structural migration. It deliberately includes difficult and overlapping observations. The results cannot estimate a register-wide success rate.

## From observations to steps

| Reconciliation | Count |
|---|---:|
| Original observations | 625 |
| Additional observations from splitting 91 combined entries | +115 |
| Observations carrying a second mapping for the same action | −6 |
| Reviewed steps across records | 734 |
| Direct cross-record repeats within an operation | −68 |
| Steps after removing those repeats | **666** |
| Single observations | 511 |
| Inseparable aggregates | 155 |

The [review ledger](batch-01.csv) has one row per reviewed **mapping**. `original_step` locates the observation before review. `review_step` identifies each part after splitting. `step` is the current ID after combining equivalent actions. Six retired IDs remain in their incident's `retired_step_ids`. `canonical_step` is populated for a direct repeat of another record's action. The two reductions above apply to different kinds of overlap.

Read `basis` with the cited source and the step note. Each group received a separate evidence check. The ledger cites 62 sources. S703, S865 and S1139 resolve the three missing step citations in C538, C616 and C753. The two C669 steps that also listed comparison material now cite only the relevant evidence. Where a source establishes activity without its result, the step has a review date and no outcome.

## Findings that affect counting

- C158 separates the failed first attempt from the subsequent success. Substantial evidence of AI use at the incident level still leaves the individual performers unknown.
- C190 separates human and agent observations. Each parent occurrence links directly to C191 or C192. The first survey reached a finding. The second survey had both findings and unanswered requests. No exact failure count is inferred.
- C753 distinguishes the two customers with confirmed access from the other 13 whose outcomes remain unresolved. The 27 servers in the report use a different unit.
- C642 separates a documented refusal from the later accepted revision. A later success cannot change the earlier refusal.
- C779's task ledger does not establish that intended losses occurred. The step results remain unassigned where the stated objective cannot be verified.

For the original ID in each of 217 entries that lacked a performer, 205 remain unknown, six have evidence for AI and six for human activity. These counts track original IDs only. Newly separated actions carry their own assessments.

## Reproduce the coverage

The following query runs on the v2 SQLite export. It groups by the reported objective and scope, counts a step once across mappings and leaves unknown outcomes visible. On this batch the 511 individual observations include 347 known results, and the 155 aggregates include 110 known results. Aggregate rows do not represent individual trials.

```sql
SELECT COALESCE(tactic, 'unknown') AS objective,
       aggregate,
       COUNT(*) AS reviewed,
       SUM(outcome <> 'unknown') AS known,
       SUM(outcome = 'unknown') AS unknown
FROM incident_steps
WHERE checked IS NOT NULL AND same_as IS NULL
GROUP BY tactic, aggregate
ORDER BY objective, aggregate;
```

The query covers all reviewed steps in a build. To reproduce these counts after further batches, run it on this review's revision.

## Reading v2 data

Every incident carries the integer `schema_version: 2`. The step table owns the evidence, performer and result. The mapping table contains just the three keys. To retrieve a mapping and its evidence, join on both local identifiers.

```sql
SELECT s.incident, s.step_id, m.technique, s.performed_by, s.outcome, s.note, s.sources
FROM incident_steps AS s
JOIN incident_techniques AS m USING (incident, step_id)
WHERE s.checked IS NOT NULL;
```

Use the first query for step counts. The second may return several rows for one action.
