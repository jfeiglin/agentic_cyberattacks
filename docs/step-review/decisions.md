# Step review decisions

Use the reported action and its immediate objective. Check the report, including the subject, time, target and scope, before assigning a result. A mapping establishes a classification only. Read [the methodology](../../METHODOLOGY.md#steps-and-outcomes) alongside these rules.

## Reading a report

| Evidence | Decision |
|---|---|
| The action achieved its objective | `succeeded` |
| One attempt achieved an identifiable part of its objective | `partially_succeeded` |
| The attempt failed, with no established defensive intervention | `failed` |
| A control or person prevented completion | `blocked`. Identify the intervention when possible. An explicit model refusal counts. A refused connection alone gives no cause. |
| A source combines inseparable attempts with both successful and unsuccessful results | `aggregate: true` with `mixed`. Preserve known counts, units and denominators. |
| A source combines several attempts with the same established result | Mark the aggregate and give that result. |
| Instructions, code, capabilities, intent, an attempt, or absence of further reporting | Omit the result unless separate evidence establishes it. Retain a review date when the report was checked. |

A single activity may include many requests or objects. Set `aggregate` only for a combined account of separate attempts. Split distinguishable attempts, such as a refusal followed by a separate successful retry, or parallel work by a human and an agent. If one broad observation cannot yet be separated reliably, preserve its uncertainty. An operation's overall result never supplies a missing step result.

## Evidence by tactic

Select the primary tactic only when the objective resolves it. Use the pinned IDs from [Enterprise ATT&CK and ATLAS](../../schema/mitre). Similar tactic names in the two frameworks share a decision rule below.

| Tactic | Evidence for success | Insufficient on its own |
|---|---|---|
| Reconnaissance | Information on the external subject was obtained | Queries sent |
| Resource Development | A usable resource was acquired, created or staged for the stated purpose | Search or plan |
| Initial Access | Access was obtained to the stated target | An exposure or possible path |
| Execution | The intended action actually ran | Authored, proposed or submitted content |
| Persistence | A continuing access mechanism was established | A creation request |
| Privilege Escalation | Increased privileges were obtained | An opportunity to elevate |
| Stealth or Defense Evasion | The stated concealment or bypass objective was achieved | A workaround was suggested or no alert was reported |
| Defense Impairment | A protective function was impaired | An attempted change |
| Credential Access | Credential material was obtained | A search for it |
| Discovery | Information about an environment was learned | A request with no observed result |
| Lateral Movement | Access to the second system was established | Connection attempts |
| Collection | The intended data was read, returned or gathered | A list of data sources |
| Command and Control | The intended communication channel worked | Configuration alone |
| Exfiltration | The intended transfer out of the environment occurred | Local staging |
| Impact | The specified effect occurred | Deployment without confirmation of the effect |
| AI Model Access | The actor obtained the specified access to the model | Possession of a possible access route |
| AI Attack Adaptation | The reported adaptation was implemented and met the specified intermediate objective | An idea or a generic capability |

Judge a model response against the particular request. A refusal is evidence for the refused attempt. A later change in model, route or client settings establishes no outcome on its own.

## Attribution and counting

- Name a performer only on step-specific evidence. A human setting a goal for an agent does not by itself establish `both`. Use `both` for joint performance or step-by-step direction. An AI author and the executor of its work can be different.
- Use reported status for what the investigator states. Give the source's uncertainty when expressed. Use inferred status and confidence only for a conclusion backed by specific evidence. Distinguish the two assessments even when they share a citation.
- Cite the report on this incident and identify the relevant observation in the note. Comparison material can inform review but cannot support a finding. Preserve unknowns if the report does not resolve a question.
- For an exact repeat in a campaign and a child record, prefer the most specific occurrence as canonical. Link the other directly with `same_as`. Matching techniques alone do not establish identity. Do not equate a population with one member.
- Keep stable step IDs, record any splits, and reconcile old and new evidence. Cite a reviewed step even if both performer and outcome remain unknown. Leave inaccessible evidence unchecked.
- Count steps once and compare outcomes within tactics. Report the known denominator and unknown count separately. Keep aggregates and individual attempts separate. Victim disclosures and vendor or honeypot observations select for different results.

## Calibration before batch 01

Three reviewers independently coded the same 44 observations from 21 records in 19 operations. They had the old action descriptions and 19 cited reports. The input omitted the existing performer field. The sample deliberately includes repeat observations, unclear attempts, defensive interventions and overlapping campaigns. Nine observations used ATLAS and 35 used ATT&CK. These figures measure reviewer agreement on this sample only.

| Field | All three agreed |
|---|---:|
| Outcome | 39 / 44 |
| Performer | 40 / 44 |
| Aggregate | 38 / 44 |
| Intervention, including blanks | 44 / 44 |
| All four fields | 30 / 44 |

[Original votes](calibration.csv) refer to the initial observations on `fa42427`, before any splits. In this file `unknown` is a reviewer label. Incident YAML omits unknown outcomes. Source checks resolve disagreements, even when two reviewers concur.

| Original observations | Decision from review |
|---|---|
| C050/012 and C053/005 | Distinguish what a script was meant to recover from what actually came back. Look for affirmative evidence. |
| C158/012 and C158/024 | Split the unsuccessful first attempt from the subsequent completed one. Evidence linking AI to the incident as a whole cannot resolve who performed a specific transfer. |
| C190/002 and C190/003 | Separate the human and agent workflows. Judge information gathering by what was learned and acquisition by what was obtained. Later execution is separate. |
| C779/004 | A ledger target or task status cannot establish an actual loss. Keep unaccounted tasks unresolved. |
| C099/004 and C100/003 | Distinguish specific joint action from a general instruction. Resolve the campaign and child to the same occurrence. |
| C006/001, C050/017, C053/009, C622/011 and C880/002 | A count of requests, objects, scripts or methods does not establish multiple independent attempts. Use the unit the source describes. |
