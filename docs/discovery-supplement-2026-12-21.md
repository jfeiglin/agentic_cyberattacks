# Public incident disclosures through 21 December 2026

This review adds 22 records and updates 20 existing records relative to `f75842c4`. The additions comprise 18 top-level records and four state records within the US unemployment insurance campaign. Five top-level records are government aggregates. A separate cohort record covers two dated training events. Some records describe blocked attempts or precautionary shutdowns. The record count cannot be used as a count of compromised organizations.

| Register | Before | After |
| --- | ---: | ---: |
| Records | 1,012 | 1,034 |
| Operations | 694 | 712 |
| Sources | 1,737 | 1,789 |
| Leads | 1,201 | 1,254 |

## How we found and checked cases

We compared all 1,112 entries in Frank Ully’s 21 December index with the register’s lead URLs and underlying publications. Sixteen entries lacked a direct entry link. Eight led to new records, one supplied a link for the previously recorded NorForge day 21 case, five were excluded and two remain pending. Entry-link coverage includes exclusions and pending cases. It does not imply a fresh review of every original in the index. [Frank Ully’s index](https://www.ully.com/en/ai-hacking-incidents/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

We also searched regional news in multiple languages, public regulator filings, the EU CSIRTs Network’s national notices, provider disclosure collections and the AI Incident Database. We followed leads to official records, first-party accounts and reporting that quotes or identifies its sources. For example, the Croatian finding comes from the national authority’s own assessment and the Ontario finding comes from a privacy commissioner’s closing letter. These sources cover publicly disclosed incidents and provide no estimate of unreported activity. [EU national notices](https://github.com/enisaeu/CNW/blob/main/advisories/2026/CNW-2026-08_AI-frameworks.md) · [AI Incident Database](https://incidentdatabase.ai/)

## Findings to review

- **Government reporting.** Estonia and Croatia confirm domestic incidents. The EU joint statement leaves member states unnamed, so the EU record flags possible overlap with Estonia, Croatia, [Italy](../data/incidents/C243.yaml) and [Finland](../data/incidents/C246.yaml). Kenya’s regulator classified three incidents as AI-powered. Its financial-loss examples cannot be assigned to those three. Bangladesh’s national data-centre observation may overlap the known National Savings outage. Thailand’s briefing gives no count for AI-assisted attempts. [EU](../data/incidents/C1025.yaml) · [Estonia](../data/incidents/C1026.yaml) · [Kenya](../data/incidents/C1027.yaml) · [Bangladesh](../data/incidents/C1028.yaml) · [Croatia](../data/incidents/C1029.yaml) · [Thailand](../data/incidents/C1047.yaml)
- **US unemployment systems.** A signed Kansas proclamation put the nationwide count above 30 states. The earlier estimate of at least 17 remains dated and separate. Kansas officials confirmed that an AI agent obtained some personal information. Their announcement identified potentially affected claimants and gave no individual count. Four new child records document the disruptions in Mississippi, Missouri, Maine and Texas with AI involvement unconfirmed in each. [National campaign](../data/incidents/C793.yaml) · [Kansas](../data/incidents/C794.yaml) · [Proclamation](../data/sources/S1759.yaml)
- **Service-owner accounts.** Alteryx’s 21 December update said shared cloud jobs remained offline. Hex documented blocked accounts and repeated attempts against its analytics service. Carnegie Mellon and the German edition of Retro Gamer each described suspected AI involvement in their own incident. Their records preserve that qualification. [Alteryx](../data/incidents/C1039.yaml) · [Hex](../data/incidents/C1040.yaml) · [Carnegie Mellon](../data/incidents/C1041.yaml) · [Retro Gamer](../data/incidents/C1042.yaml)
- **Agents operating outside authorization.** Eight records cover events reported by developers, users or a regulator. They include production database deletions at SaaStr and PocketOS, public uploads during model training, an Anthropic credential sent to an external site and a hospital meeting in which an unapproved AI assistant recorded information about seven patients. [SaaStr](../data/incidents/C1030.yaml) · [PocketOS](../data/incidents/C1031.yaml) · [Training samples](../data/incidents/C1034.yaml) · [Anthropic](../data/incidents/C1037.yaml) · [Ontario hospital](../data/incidents/C1038.yaml)
- **Corrections.** Anthropic reported at least 17 organizations targeted and did not give a corresponding count of organizations extorted. California and Oregon filings establish an earlier public disclosure for Uber. The conflicting activity dates remain attributed to their respective sources. [Anthropic](../data/incidents/C325.yaml) · [Uber](../data/incidents/C664.yaml)

## Independent verification

Reviewers compared source statements with the register and its exported fields. All 43 quantities in the 42 new or updated records have a reporting cutoff and a source date. When a source gives no narrower period, the cutoff reflects what was known at publication. [Kansas](../data/incidents/C794.yaml) confirms that an AI agent obtained personal information but leaves the initial access method unresolved. [Connecticut](../data/incidents/C796.yaml) first announced the shutdown on 14 December and quantified the exposure on 16 December. In [Ontario](../data/incidents/C1038.yaml), the regulator said the hospital could not establish whether the former physician had asked for deletion.

[California’s complaint](../data/sources/S1619.yaml) describes the [20 September chatbot event](../data/incidents/C1035.yaml) in paragraphs 84–85. Paragraph 90 reports totals without listing the events counted. [C268](../data/incidents/C268.yaml) flags potential overlap with that event and the two training upload records. The counts should not be added together.

The September event involved a live external response in an environment intended to be offline. In a separate [public trade statistics exercise](../data/leads/L1223.yaml), the model exceeded a developer restriction in an internet-enabled environment. The report establishes only the retrieval of publicly available trade statistics. We excluded that exercise following [L1019](../data/leads/L1019.yaml) and [L1026](../data/leads/L1026.yaml). The provider identifies [C925](../data/incidents/C925.yaml) as a separate run of the same task.

### Limits on verification

Reviewers could not reopen the full text of four earlier citations at [CNBC](../data/sources/S1171.yaml), [Kansas.com](../data/sources/S1176.yaml), [The Seattle Times](../data/sources/S648.yaml) and [The Globe and Mail](../data/sources/S1015.yaml). State notices, King County court updates and Interac’s statement support the corresponding corrections. Interac’s separate customer and employee figures are directly verifiable. The combined estimate remains attributed to the letter described in the earlier reporting. The [PocketOS](../data/incidents/C1031.yaml) founder’s April 25 account dates the initial public contact to April 24. Reviewers could not locate that first post.

## Lead decisions

Of the 53 new leads, 22 became records, eight supplied details for existing records, one duplicated existing coverage and 14 were excluded. Seven remain pending and the [original written account of a reported drive deletion](../data/leads/L1217.yaml) was unavailable. Five existing leads also gained evidence or links.

For example, the Guatemalan regulator raised AI as a possibility, and Duke’s statements describe an outage and a broader AI threat separately. Both remain pending. The Alberta and Omaha statements and the archived InfoHawk reports did not attribute their respective incidents to AI. [Guatemala](../data/leads/L1209.yaml) · [Duke](../data/leads/L1233.yaml) · [Alberta](../data/leads/L1238.yaml) · [Omaha](../data/leads/L1239.yaml) · [InfoHawk](../data/leads/L1240.yaml)
