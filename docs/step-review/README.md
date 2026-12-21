# Step outcomes and performers

This review is frozen at [40f0be5](https://github.com/jfeiglin/agentic_cyberattacks/tree/40f0be5a289cc4449d10c8d14f56028dc58c8f2e). Use that revision for the checks below. The [subsequent mapping audit](../mapping-audit/README.md) tracks additions and corrections.

The 21 December 2026 review accounts for all **5,814 original observations** in 1,012 records across 694 operations. Reviewers could check **5,753 (99.0%)** against the cited evidence. For the other **61**, the source was unavailable or did not establish the specific action. Those observations retain their original descriptions and attributions with no review date. The 140 records without steps remain in the [register](register.csv).

Each batch keeps entire operations together. An initial reader assessed the objective, immediate result and performer for each observation. A second reviewer checked the decisions and identified distinct attempts and repeated actions. The [decision table](decisions.md) covers evidence by tactic, model refusals, aggregates and attribution. See [batch 01](batch-01.md) for the calibration cases.

## Reconciliation

The [structural migration](../migrations/steps-v2/README.md) assigned the original IDs. Each row in a batch ledger follows an original mapping through the review.

| Batch | Originals | Added by splitting | Retired by joining | Current steps | Cross-record repeats | Unchecked |
|---|---:|---:|---:|---:|---:|---:|
| [01](batch-01.csv) | 625 | 115 | 6 | 734 | 68 | 0 |
| [02](batch-02.csv) | 428 | 28 | 7 | 449 | 0 | 1 |
| [03](batch-03.csv) | 441 | 30 | 4 | 467 | 9 | 3 |
| [04](batch-04.csv) | 428 | 32 | 9 | 451 | 4 | 0 |
| [05](batch-05.csv) | 427 | 44 | 8 | 463 | 12 | 2 |
| [06](batch-06.csv) | 432 | 40 | 9 | 463 | 21 | 0 |
| [07](batch-07.csv) | 433 | 41 | 2 | 472 | 11 | 2 |
| [08](batch-08.csv) | 441 | 52 | 8 | 485 | 13 | 9 |
| [09](batch-09.csv) | 433 | 54 | 5 | 482 | 24 | 19 |
| [10](batch-10.csv) | 442 | 83 | 4 | 521 | 41 | 12 |
| [11](batch-11.csv) | 444 | 55 | 5 | 494 | 5 | 12 |
| [12](batch-12.csv) | 444 | 80 | 13 | 511 | 13 | 0 |
| [13](batch-13.csv) | 396 | 45 | 6 | 435 | 17 | 1 |
| **Total** | **5,814** | **699** | **86** | **6,427** | **238** | **61** |

- `original_step` identifies the original observation. `review_step` distinguishes the parts after a split. Separate attempts can have different results, even if both use the same technique.
- `step` is the current action. A single action with several mappings has one step ID. After a join, the unused ID is recorded in `retired_step_ids`.
- `canonical_step` is the direct `same_as` target of a second account of the same occurrence. Exclude those repeats when counting across records. An aggregate and an individual case within it can still overlap.
- `basis` states the evidence or the limitation. A date in `checked` with an omitted outcome means the action was reviewed and the result is unknown. In the export, this appears as `unknown`. A blank date signals an unverified observation.

The 6,427 current steps include 6,366 checked steps. Removing 238 direct repeats from the checked set leaves 6,128 observations.

| Reviewed observations after removing repeats | Total | Known outcome | Unknown outcome |
|---|---:|---:|---:|
| Individual actions | 4,609 | 3,417 | 1,192 |
| Inseparable aggregates | 1,519 | 1,148 | 371 |

For the 2,964 original IDs without a known performer, 2,720 remain unknown. Step-specific evidence supports AI for 190, a human for 49 and joint performance for 5. These counts follow the original part through joins and exclude additional parts created by splitting. A model or harness named elsewhere in an incident cannot establish who acted on a particular step.

## Gaps in source coverage

Filter each ledger for an empty `checked` value to see the exact IDs, citations and reason. Each count below refers to an original observation. Partial or inaccessible reporting can leave only some of an incident's steps unchecked.

| Batch | Records with gaps | Unchecked |
|---|---|---:|
| [02](batch-02.csv) | [C704](../../data/incidents/C704.yaml) (1) | 1 |
| [03](batch-03.csv) | [C461](../../data/incidents/C461.yaml) (1), [C550](../../data/incidents/C550.yaml) (1), [C621](../../data/incidents/C621.yaml) (1) | 3 |
| [05](batch-05.csv) | [C038](../../data/incidents/C038.yaml) (2) | 2 |
| [07](batch-07.csv) | [C821](../../data/incidents/C821.yaml) (2) | 2 |
| [08](batch-08.csv) | [C546](../../data/incidents/C546.yaml) (2), [C820](../../data/incidents/C820.yaml) (7) | 9 |
| [09](batch-09.csv) | [C346](../../data/incidents/C346.yaml) (1), [C514](../../data/incidents/C514.yaml) (11), [C515](../../data/incidents/C515.yaml) (6), [C843](../../data/incidents/C843.yaml) (1) | 19 |
| [10](batch-10.csv) | [C345](../../data/incidents/C345.yaml) (2), [C628](../../data/incidents/C628.yaml) (2), [C681](../../data/incidents/C681.yaml) (2), [C682](../../data/incidents/C682.yaml) (6) | 12 |
| [11](batch-11.csv) | [C479](../../data/incidents/C479.yaml) (6), [C845](../../data/incidents/C845.yaml) (6) | 12 |
| [13](batch-13.csv) | [C010](../../data/incidents/C010.yaml) (1) | 1 |

## Reproduce the counts

Use `acr build` followed by `python docs/step-review/reconcile.py` from the repository root on this review revision. The check compares the migration and batch registers with the exported incidents, steps and technique links. The ledgers are historical snapshots. Later changes to the register can legitimately differ from them.

Group results by tactic and keep aggregates separate. In each group, use known outcomes as the denominator and show unknowns alongside them. An aggregate counts once regardless of how many attempts it describes. Where two records classify the same action differently, the canonical record supplies the tactic for the operation count.

```sql
SELECT COALESCE(tactic, 'unknown') AS objective, aggregate,
       COUNT(*) AS reviewed,
       SUM(outcome <> 'unknown') AS known,
       SUM(outcome = 'unknown') AS unknown,
       SUM(outcome = 'succeeded') AS succeeded,
       SUM(outcome = 'partially_succeeded') AS partial,
       SUM(outcome = 'blocked') AS blocked,
       SUM(outcome = 'failed') AS failed,
       SUM(outcome = 'mixed') AS mixed
FROM incident_steps
WHERE checked IS NOT NULL AND same_as IS NULL
GROUP BY tactic, aggregate
ORDER BY objective, aggregate;
```

Victim disclosures tend to describe successful intrusions. Vendor telemetry and honeypots often include failed or blocked attempts. Differences in reporting and in the objectives themselves limit comparisons between tactics. The register cannot estimate a general probability of success.

## Reading v2 data

Every incident carries the integer `schema_version: 2`. The step table owns the evidence, performer and result. The mapping table contains just the three keys. To retrieve a mapping and its evidence, join on both local identifiers.

```sql
SELECT s.incident, s.step_id, m.technique, s.performed_by, s.outcome, s.note, s.sources
FROM incident_steps AS s
JOIN incident_techniques AS m USING (incident, step_id)
WHERE s.checked IS NOT NULL;
```

Use the first query for step counts. The second may return several rows for one action.
