# Model safeguard evidence, 21 December 2026

This is the original 300-record review. See the [migration report](safeguard-migration/README.md) for the current schema, refinements and queries.

Of 1,012 incident records in 694 operations, **132 records in 96 operations** describe a method directed at model safeguards. Sources report the method for 118 records. The register infers it for 14. These figures count descriptions of methods. They cannot tell us how often a model complied or which model is safer.

## Coverage

The [review index](safeguard-review-2026-12-21.csv) lists the 300 assessments by record and operation ID. It gives the earlier and reviewed classifications, attempted methods, evidence status, confidence and source IDs. It is a dated snapshot for comparing the findings with the register.

We screened the incident records and their linked public reporting for evidence about model responses, client controls and access. We kept campaign findings at the campaign level unless a source tied them to a child event or the same deployment. The review added no operations.

| Assessment | Before | After |
|---|---:|---:|
| Records with a safeguard assessment | 215 | 300 |
| Assessment with a field-level citation | 207 | 300 |
| At least one classification in `value` | 210 | 195 |
| Relevant evidence without a classification in `value` | 5 | 105 |
| No safeguard assessment | 797 | 712 |

The 300 assessments span 199 operations. We added evidence to 85 previously blank records. Of all records, 25 gained their first classification and 40 lost their last one because the evidence was too limited. The notes preserve refusals, restricted test settings, uncertain claims and findings that could only be attributed to a wider operation. A blank field means the review found no usable evidence for that record.

## Reading the results

| What the evidence describes | Records | Operations | Reported records | Inferred records |
|---|---:|---:|---:|---:|
| Method directed at model safeguards | 132 | 96 | 118 | 14 |
| Change to client controls or approval checks | 27 | 20 | 23 | 4 |
| Access route or hosting arrangement | 84 | 46 | 51 | 33 |
| No circumvention needed | 1 | 1 | 0 | 1 |
| Any classification, counted once | 195 | 126 | 148 | 47 |

Rows overlap. Among the 132 records concerning model safeguards, 91 describe a pretext, 42 a jailbreak prompt, 30 modified weights, eight a model switch linked to a refusal and four task splitting. One record can have several classifications. A source may report a suspicion or a vendor claim. Check the confidence and note before treating a report as confirmation.

Five records have an `attempted_only` entry. Four have no other classification. [C608](../data/incidents/C608.yaml) also has evidence of other methods in use. The chart excludes all attempt-only entries.

| Example | How the evidence was handled |
|---|---|
| [C085](../data/incidents/C085.yaml) | The source connects a model switch to refusals and describes a client change. Its effect on model behavior remains unknown. |
| [C607](../data/incidents/C607.yaml) | Reduced human approval checks describe local oversight. The model's refusal behavior is unknown. |
| [C879](../data/incidents/C879.yaml) | A decoy recorded the attempts and returned refusals. Only the attempts are counted. |
| [C983](../data/incidents/C983.yaml) | Account takeover explains access to the assistant. The source gives no evidence that its content controls changed. |
| [C265](../data/incidents/C265.yaml) | The source describes an internal evaluation with special settings. Production behavior remains unknown. |

## Limits and verification

The 298 dated assessments reference 238 distinct sources. Some reports were available only in part. Two earlier assessments retain their citations without a new check date. For [C322](../data/incidents/C322.yaml), the accessible text of S327 supported the access finding, but the diagram behind the pretext finding could not be rechecked. For [C479](../data/incidents/C479.yaml), S561 was unavailable and the existing inference remains unchanged.

See the [coding rules](../METHODOLOGY.md#model-safeguards) and [vocabulary](../schema/vocab/safeguard_bypass.yaml). The incidents export contains the `safeguard_bypass` columns, including notes and source IDs. For chart totals, use `total_operations` once per method. An operation can appear under multiple model families. A record with multiple models does not establish which one responded.
