# Public incident disclosures through 21 December 2026

This review adds 23 records and updates 15 existing records relative to `f75842c4`. The additions comprise 19 top-level records and four children of the US unemployment insurance aggregate. Five top-level records are government aggregates. One covers two dated training events. The 23 records therefore do not represent 23 separately compromised organizations.

| Register | Before | After |
| --- | ---: | ---: |
| Records | 1,012 | 1,035 |
| Operations | 694 | 713 |
| Sources | 1,737 | 1,783 |
| Leads | 1,201 | 1,251 |

## How we found and checked cases

We compared all 1,112 entries in Frank Ully’s 21 December index with the register’s lead URLs and underlying publications. Sixteen entries lacked a direct entry link. One was a new link for the previously recorded NorForge day 21 case. All 16 now have a lead disposition or a link to their existing lead. Entry-link coverage includes exclusions and pending cases. It does not imply a fresh review of every original in the index. [Frank Ully’s index](https://www.ully.com/en/ai-hacking-incidents/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

We also searched regional news in multiple languages, public regulator filings, the EU CSIRTs Network’s national notices, provider disclosure collections and the AI Incident Database. We followed leads to official records, first-party accounts and reporting that quotes or identifies its sources. For example, the Croatian finding comes from the national authority’s own assessment and the Ontario finding comes from a privacy commissioner’s closing letter. These sources cover publicly disclosed incidents and provide no estimate of unreported activity. [EU national notices](https://github.com/enisaeu/CNW/blob/main/advisories/2026/CNW-2026-08_AI-frameworks.md) · [AI Incident Database](https://incidentdatabase.ai/)

## Findings to review

- **Government reporting.** Estonia and Croatia confirm domestic incidents. The EU joint statement leaves member states unnamed, so both national records carry possible-overlap links. Kenya’s regulator classified three incidents as AI-powered. Its financial-loss examples cannot be assigned to those three. Bangladesh’s national data-centre observation may overlap the known National Savings outage. Thailand’s briefing gives no count for AI-assisted attempts. [EU](../data/incidents/C1025.yaml) · [Estonia](../data/incidents/C1026.yaml) · [Kenya](../data/incidents/C1027.yaml) · [Bangladesh](../data/incidents/C1028.yaml) · [Croatia](../data/incidents/C1029.yaml) · [Thailand](../data/incidents/C1047.yaml)
- **US unemployment systems.** A signed Kansas proclamation put the nationwide count above 30 states. The earlier estimate of at least 17 remains dated and separate. Kansas officials confirmed that an AI agent obtained some personal information. Their announcement identified potentially affected claimants and gave no individual count. Four new child records document the disruptions in Mississippi, Missouri, Maine and Texas with AI involvement unconfirmed in each. [National aggregate](../data/incidents/C793.yaml) · [Kansas](../data/incidents/C794.yaml) · [Proclamation](../data/sources/S1759.yaml)
- **Service-owner accounts.** Alteryx’s 21 December update said shared cloud jobs remained offline. Hex documented blocked accounts and repeated attempts against its analytics service. Carnegie Mellon and the German edition of Retro Gamer each described suspected AI involvement in their own incident. Their records preserve that qualification. [Alteryx](../data/incidents/C1039.yaml) · [Hex](../data/incidents/C1040.yaml) · [Carnegie Mellon](../data/incidents/C1041.yaml) · [Retro Gamer](../data/incidents/C1042.yaml)
- **Agents operating outside authorization.** Nine records cover events reported by developers, users or a regulator. They include production database deletions at SaaStr and PocketOS, public uploads during model training, an Anthropic credential sent to an external site and a hospital meeting in which an unapproved AI assistant recorded information about seven patients. [SaaStr](../data/incidents/C1030.yaml) · [PocketOS](../data/incidents/C1031.yaml) · [Training samples](../data/incidents/C1034.yaml) · [Anthropic](../data/incidents/C1037.yaml) · [Ontario hospital](../data/incidents/C1038.yaml)
- **Corrections.** Anthropic reported at least 17 organizations targeted and did not give a corresponding count of organizations extorted. California and Oregon filings establish an earlier public disclosure for Uber. The conflicting activity dates remain attributed to their respective sources. [Anthropic](../data/incidents/C325.yaml) · [Uber](../data/incidents/C664.yaml)

## Lead decisions

Of the 50 new leads, 23 were added, five supplied detail for existing records, one duplicated existing coverage, and 13 were excluded. Seven remain pending and one original was unavailable. Five existing leads also gained evidence or links.

For example, the Guatemalan regulator raised AI as a possibility, and Duke’s statements describe an outage and a broader AI threat separately. Both remain pending. The Alberta and Omaha statements and the archived InfoHawk reports did not attribute their respective incidents to AI. [Guatemala](../data/leads/L1209.yaml) · [Duke](../data/leads/L1233.yaml) · [Alberta](../data/leads/L1238.yaml) · [Omaha](../data/leads/L1239.yaml) · [InfoHawk](../data/leads/L1240.yaml)
