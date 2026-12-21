# Safeguards, client controls and model access

This report and its ledgers describe [the safeguard merge](https://github.com/jfeiglin/agentic_cyberattacks/tree/ab939b1cec620c531731e948c40c304e4534898a). The [subsequent evidence review](../evidence-recovery/README.md) adds a finding for C546, bringing the register to 309 assessments and 39 established client control findings.

The [original review](../safeguard-review-2026-12-21.md) contained 300 assessments on [the mapping merge](https://github.com/jfeiglin/agentic_cyberattacks/tree/9b2bba0c8115b4749c5b2e58f423dd202d192f6d). The [structural split](https://github.com/jfeiglin/agentic_cyberattacks/commit/c394c55) preserved every classification, attempted-only finding, note, attribution, confidence, citation and review date. It split 195 records with an established classification and preserved all 105 without one, including four with attempts only. A fifth record documented both use and an attempt involving different methods.

The next pass checked step links for all 300 and screened the remaining 712 records. The [refinements](refinements.csv) describe every field changed after the structural split, including eight new reviews. Two existing reviews now have source check dates. C322's workflow diagram confirms the authorization story and S561's archived report supports C479's inference. The migration build had **308 dated assessments**. Of these, 195 have an established finding, 15 have attempts only and 98 retain evidence without a classification. The remaining 704 records have no assessment. Silence about a safeguard does not tell us whether it worked.

| Finding category | Established | Attempted only |
|---|---:|---:|
| Model safeguard methods | 172 | 20 |
| Client controls | 38 | 1 |
| Model access routes | 96 | 1 |
| Explicit compliance without circumvention | 1 | 0 |

Each cell counts incident and finding pairs. One report can identify multiple methods. The **329 findings** include 22 attempted-only entries across 18 incidents. The notes distinguish changes made to an operator's environment, behavior directed at a victim's assistant and observations at a decoy. The shared assessment status describes the report or inference for the record. Consult the note for different levels of certainty within an assessment.

## How to query the evidence

The incident object is `ai.safeguards`. Its three lists are `methods`, `client_controls` and `access_routes`. Separate fields preserve `attempted_only` and the explicit `none_needed` finding. Each action may reference specific findings through `safeguard_refs`. Both reviews must be dated and share an incident citation. The result and performer stay on the step. An access route alone establishes no safeguard outcome.

The [A](a-links.csv), [B](b-links.csv), [C](c-links.csv), [D](d-links.csv), [E](e-links.csv), [F](f-links.csv) and [additional](new-links.csv) ledgers give the scope decisions. The 204 links cover 166 distinct actions across 113 incidents. The rest of the evidence remains available at incident level. For example, a shared relay can be documented without knowing which model call used it.

This query returns all access findings, including those with no step link. Restrict the category to `client`, `safeguard` or `no_bypass` for the other groups. Count rows of `incident_safeguards` before joining to steps for incident-level frequencies.

```sql
SELECT f.incident, f.finding, f.attempted_only, i.safeguard_note,
       s.step_id, s.outcome, s.checked, s.same_as
FROM incident_safeguards AS f
JOIN incidents AS i ON i.id = f.incident
LEFT JOIN step_safeguards AS l USING (incident, finding)
LEFT JOIN incident_steps AS s USING (incident, step_id)
WHERE f.category = 'access';
```

Run `acr build` and `python docs/safeguard-migration/reconcile.py` at the migration revision with the mapping merge in local history. The check reconstructs the split from the pinned Git snapshot, compares the earlier review, verifies every refinement and checks all incident and step links against the exports.
