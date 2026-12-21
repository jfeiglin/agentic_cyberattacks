# Discovery review · 21 December 2026

The review added **118 records** and updated **21 existing records** relative to `a9c8cb6`. The 84 new operations comprise 59 individual incidents, 14 campaigns, six cohorts and five observations. Of the 34 new child records, eight belong to existing operations and 26 to new ones. Campaign counts can already include their children.

| Register | Before | After | Change |
|---|---:|---:|---:|
| Operations | 610 | 694 | +84 |
| Records, including children | 894 | 1,012 | +118 |
| Sources | 1,376 | 1,500 | +124 |
| Leads | 1,047 | 1,201 | +154 |
| Organizations | 381 | 426 | +45 |
| Actors | 72 | 74 | +2 |
| Harnesses | 71 | 73 | +2 |
| Models | 77 | 77 | 0 |

## What the review covered

We reviewed public disclosures in three consecutive windows, newest first. We then revisited the 47 pending leads and 20 unavailable originals on the starting branch. The search stopped after that queue. Older incidents can appear when a recent report discloses them or an existing lead supplies new evidence. For example, the April PromptMink report came from [L896](../data/leads/L896.yaml).

| Disclosure window in 2026 | Index entries | Prior entry links | Other shared source URLs | No prior match |
|---|---:|---:|---:|---:|
| 22 November – 21 December | 380 | 224 | 48 | 108 |
| 23 October – 21 November | 245 | 227 | 0 | 18 |
| 23 September – 22 October | 99 | 91 | 1 | 7 |
| **Total** | **724** | **542** | **49** | **133** |

The table measures discovery coverage against [Frank Ully’s AI hacking incidents index](https://www.ully.com/en/ai-hacking-incidents/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). We matched individual entry links, then compared the URLs of the original publications. All 724 entries now link to 681 distinct leads through the URLs in the lead files. One investigation can cover several index entries. A prior link establishes that a lead exists. The review did not independently re-read every previously resolved source.

Other searches covered owner statements, regulatory filings, police notices, incident responders, public research and provider reports. Regional news searches covered 18 national editions. The regional and public-sector searches returned 3,012 and 1,298 headline rows respectively, including syndication, unrelated stories and overlap between searches. We used these feeds and the index for discovery. The records cite the underlying reports.

Examples of direct checks include [JPCERT/CC](../data/incidents/C945.yaml), [Maryland’s BEACON update](../data/incidents/C795.yaml), [OpenAI’s training evaluation](../data/incidents/C925.yaml) and [NorForge’s day 21 disclosure](../data/incidents/C1001.yaml). Some search services limited requests, several originals required a login or payment, and the oldest window had fewer accessible vendor reports. These results cannot estimate the share of all attacks that became public.

## How the leads changed

| Verdict after review | Previously pending | Previously unavailable | Newly logged |
|---|---:|---:|---:|
| Added | 11 | 2 | 80 |
| Duplicate of an incident | 18 | 1 | 10 |
| Merged into another lead | 1 | 8 | 0 |
| Folded into existing records | 0 | 0 | 7 |
| Excluded | 10 | 0 | 20 |
| Pending | 6 | 0 | 21 |
| Source unavailable | 1 | 9 | 16 |
| **Total** | **47** | **20** | **154** |

Thirteen earlier leads produced 17 new records. Nine repeated leads now point to another lead where evidence can be tracked once. An underlying question can remain open after such a merge. Sixteen of the original leads and 37 new ones remain unresolved. The resulting queue has **27 pending and 26 unavailable**. Filter the exported leads table on `pending` or `source_unavailable` for the sources and decision reasons.

## Cases to check during review

- **Repeated report or separate event.** [NorForge day 19](../data/incidents/C115.yaml) matches the product page, cookie and error response in an October case. Days [20](../data/incidents/C1017.yaml) and [21](../data/incidents/C1001.yaml) describe different systems and outcomes. Both sit under C107.
- **New evidence for a known lead.** A [Greek official](../data/incidents/C1010.yaml) associated signs of AI use with a specific attack. The source leaves the model and actions unspecified. The earlier exclusion in L816 now points to the same record as L859.
- **Attribution and overlap.** In [Operation Black Token](../data/incidents/C1023.yaml), TV Globo names ARTEX. Brazil’s Federal Police describe automation and financial losses. The victims may overlap [ZenoX’s cases](../data/incidents/C979.yaml). The police loss figure stays with the investigation.
- **Different measurements.** [CrowdStrike’s update](../data/incidents/C039.yaml) adds model calls and sessions to the existing campaign. [Symantec’s follow-up](../data/leads/L1122.yaml) updates five records, including a possible shared IT provider in C670 and C675. Count neither sessions nor reports as new victims.
- **Insufficient support.** [L1067](../data/leads/L1067.yaml) and [L1108](../data/leads/L1108.yaml) describe AI-assisted bug discovery. The reports do not establish whether AI took part in the live intrusion. Both remain pending.

## Evidence coverage in the additions

Of 118 records, 77 describe attacker-operated agents, 34 report AI use without a specific role, three involve unsanctioned agents and three involve manipulation of a victim’s agent. [C946](../data/incidents/C946.yaml) is a context record with an unconfirmed AI role. Exclude it when counting AI involvement. Source assessments vary in confidence, and the counts include attempts and observations.

| Field present on the record itself | Records out of 118 |
|---|---:|
| At least one attack phase | 104 |
| At least one specific victim sector | 95 |
| At least one mapped technique | 78 |
| At least one victim country | 53 |
| Named harness | 48 |
| Named model or model family | 8 |

A phase or technique can have an unknown performer. A named model can rest on a claim or assessment. Check the source confidence, the evidence, and any qualifications in the individual record. The [methodology](../METHODOLOGY.md) explains the counting rules.
