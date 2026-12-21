# ATT&CK and ATLAS audit · 21 December 2026

This report and its ledgers describe [the mapping merge](https://github.com/jfeiglin/agentic_cyberattacks/tree/9b2bba0c8115b4749c5b2e58f423dd202d192f6d). The [subsequent evidence review](../evidence-recovery/README.md) resolved the 45 open observations. Use the merge revision to rerun the historical check below.

The audit covered all **1,012 incidents in 694 operations** on [the post-review main branch](https://github.com/jfeiglin/agentic_cyberattacks/tree/40f0be5a289cc4449d10c8d14f56028dc58c8f2e). Each batch kept whole operations together. A second reader checked the first reader's proposals against linked reports, figures, transcripts and the [pinned catalogs](../../schema/mitre/README.md). The comparison uses Enterprise ATT&CK 20.1 and ATLAS 2026.11 throughout.

| Coverage | Before | After |
|---|---:|---:|
| Records with any mapping | 872 | 911 |
| Records with ATT&CK | 867 | 906 |
| Records with ATLAS | 65 | 391 |
| Records without a documented step | 140 | 100 |
| Steps | 6,427 | 7,353 |
| Steps with several mappings | 83 | 1,167 |
| ATT&CK links | 6,396 | 7,433 |
| ATLAS links | 117 | 1,362 |
| Steps awaiting verification | 61 | 45 |

Records can appear in both framework rows. We added 927 observations, revised the classifications of 1,017 existing steps and withdrew the last mapping from 15 steps while preserving the evidence. C044's two accounts of the same manifest write became one action. The write succeeded. The report leaves downstream installation unresolved. The retired ID remains reserved.

## Decisions

Classify the action the source describes. A model name or AI-assisted case alone cannot establish autonomous adaptation, a tool call, model access or an attempt to overcome safeguards. Require evidence of the relevant interaction. Use the narrowest supported technique and keep multiple applicable IDs on the same step. Separate distinct attempts and changes in objective. A refused model request can still have applicable mappings. Use the [outcome decision table](../step-review/decisions.md) to judge the result.

- C127's leaked credentials and the account in C156 describe the same discovery. Neither establishes a login. The C751 delivery links to the more specific observation in C1006.
- The new ATLAS classification on C158's revised approach leaves the individual performer unknown. C190 distinguishes an operator's configuration from subsequent actions by the agent.
- We recovered 16 of the 61 unchecked observations using original dashboard entries and public snapshots. The [evidence ledger](evidence.csv) lists every original gap, including 45 observations across 14 records that lacked usable evidence at the time. A source may support one action while leaving another unchecked. The [revision ledger](revisions.csv) tracks changes to existing outcomes, confidence, performers, review dates and repeat links.
- Exclude unchecked rows and direct repeats from outcome comparisons. This leaves 5,342 individual observations and 1,725 aggregates. Of these 7,067 observations, 1,727 have unknown outcomes. Report the unknowns alongside the known denominator within each tactic and population. The evidence comes from selective public disclosures.

## Batch register

The [baseline](register.csv) assigns every incident to one batch. Each record has one decision. EDIT means at least one mapping changed, KEEP means no change was supported, and GAP identifies a specific evidence limitation preventing further classification. Other decisions may also retain unchecked steps. The change ledgers contain the complete before and after mappings, the tactic, source references and an explanation. JOIN identifies the surviving step at the start of the explanation.

| Batch | Records | EDIT | KEEP | GAP | Changes |
|---|---:|---:|---:|---:|---|
| [A](a-records.csv) | 155 | 96 | 56 | 3 | [A changes](a-changes.csv) |
| [B](b-records.csv) | 179 | 103 | 75 | 1 | [B changes](b-changes.csv) |
| [C](c-records.csv) | 185 | 93 | 88 | 4 | [C changes](c-changes.csv) |
| [D](d-records.csv) | 158 | 99 | 57 | 2 | [D changes](d-changes.csv) |
| [E](e-records.csv) | 169 | 103 | 65 | 1 | [E changes](e-changes.csv) |
| [F](f-records.csv) | 166 | 94 | 69 | 3 | [F changes](f-changes.csv) |
| **Total** | **1,012** | **588** | **410** | **14** | |

Run `acr build` and `python docs/mapping-audit/reconcile.py` on the mapping merge. The check reconstructs the original technique sets from the previous review, applies every change, and compares the resulting steps, mappings, evidence gaps and revisions to the CSV exports.
