# Changelog

Releases are dated tags (`vYYYY.MM.DD`). Each one attaches the built CSV, XLSX and SQLite files and a zip of the charts and maps.

## Unreleased

- Four reports retained after the December 28 review carry low confidence in AI involvement. The new optional `ai.involvement_confidence` field appears in Atlas record details and exports. Unrated records have a blank value in the tables.

- The [December 27 review](docs/discovery-2026-12-27.md) adds 59 records across 52 new operations and seven child records. It updates eight earlier records, adds 74 sources and 90 leads, and adds Nepali to the source language vocabulary. The review includes a source ledger and a comparison of 154 previously unresolved leads.

- The [atlas](https://jfeiglin.github.io/agentic_cyberattacks/) now opens on a dashboard that answers five questions from the data. Every number opens the records it counts, and the sentences are rewritten from the counts on each build. The new `dashboard.json` holds the counts and record IDs. Records keeps the search, filters and CSV export. The Map, Search, Network and Chart Library pages are gone; their links lead to the matching section or records, and every chart image and CSV keeps its address.

- The [December register sweep](docs/discovery-2026-12-23.md) adds 286 records, 1,207 sources and 433 leads, and updates 548 existing records. It records 133 pending leads, scope decisions to review and the limits on verification.

- The [public disclosure supplement](docs/discovery-supplement-2026-12-21.md) adds 22 records, 52 sources and 53 leads. It updates 20 existing records and adds Croatian and Estonian to the source language vocabulary.

- The [evidence review](docs/evidence-recovery/README.md) accounts for the 45 steps left open by the mapping audit. Seven additional steps separate distinct actions, two IDs were joined and reserved, and two parent steps now point to the corresponding child. At the close of that review, all 7,358 steps had review dates. The exports contained 7,430 ATT&CK and 1,362 ATLAS links. C546 adds a client approval control.

- Added [tactic-level outcomes and intervention charts](docs/step-charts/README.md) with downloadable counts, known denominators, unknowns and distinct operation totals. Individual actions and inseparable groups are separate populations.

- The [safeguard split](docs/safeguard-migration/README.md) replaces the combined field and chart with separate model methods, client controls and access routes. Use `ai.safeguards` in YAML and `incident_safeguards` and `step_safeguards` in exports. The old field is rejected. All 300 existing assessments are accounted for, with eight additional reviews.

- The [ATT&CK and ATLAS audit](docs/mapping-audit/README.md) covers all 1,012 records. It added 927 steps, joined one duplicate and recorded 45 gaps for follow-up. The audit snapshot contained 7,353 observations and 8,795 links.

- **Incident schema v2 is required.** Declare `schema_version: 2` on every incident. The [migration ledgers](docs/migrations/steps-v2/README.md) account for all 5,814 original entries. The v1 reader and one-time converter are absent from the live package. Every step requires a note and at least one incident evidence source.
- **Breaking export change.** `incidents` gains `schema_version` and drops `techniques`. `incident_techniques` contains only `incident`, `step_id` and `technique`. Join it to `incident_steps` for the performer, note, sources and outcome. Both tables ship in CSV, SQLite and Excel. Quantities may link to a local step.
- The [step review](docs/step-review/README.md) accounts for all 5,814 original observations in 13 batches. The ledgers identify the unverified observations and explain the gaps. The technique chart counts each record once per technique. Different step performers within one record and technique appear under “Unknown or varies”.
- Validation and chart labels use pinned Enterprise ATT&CK 20.1 and ATLAS 2026.11 releases. The [catalog generator](schema/mitre/README.md) checks each input digest before rebuilding.
- The [model safeguard review](docs/safeguard-review-2026-12-21.md) covers 300 sourced assessments, including 85 newly documented records. The chart retains the model family breakdown and its CSV gives reported and inferred counts, categories and distinct operation totals.
- Added classifications for switching models after a refusal, changing client controls, reducing approval checks and self-hosting when the weight type is unknown. Attempts recorded only against a decoy or blocked by a safeguard can now be counted separately.

- The [December discovery review](docs/discovery-2026-12-21.md) added 84 operations and 34 child records, updated 21 existing records and revisited all 67 outstanding leads. It added 124 sources and 154 leads.
- Added Greek (`el`) and Slovenian (`sl`) to the language vocabulary and refreshed the technique labels.
- Reviewed existing cases, corrected attributions and dates, and added victim and actor assessments, model and harness citations, attack phases, detection, responses and publication metadata.
- The earlier review added 14 supporting sources for existing records and preserved their IDs.
- The technique chart now includes ATLAS alongside ATT&CK. The phase chart counts records with a known performer and reports how many phase entries it excludes. The coverage chart also requires an identified performer.
- Validated citations on steps, organization countries and actor assessments.
- Added ISO 639-1 codes `az`, `bg`, `cs`, `da`, `fi`, `he`, `is`, `it`, `lt`, `ms`, `nl`, `pl`, `ro`, `sv` and `th` to the source and operator language vocabulary.

| Export | Added columns |
|---|---|
| `incidents` | `safeguard_bypass_attempted_only`, `safeguard_bypass_status`, `safeguard_bypass_source_confidence`, `safeguard_bypass_confidence`, `safeguard_bypass_by`, `safeguard_bypass_sources`, `safeguard_bypass_note`, `safeguard_bypass_checked` |
| `incidents` | `contained`, `detection_method`, `detection_by`, `detection_note`, `victim_countries_status`, `actor_type_status`, `attacker_origin_status` |
| `incident_harnesses` | `version`, `reported_as`, `confidence`, `by`, `sources`, `note` |
| `incident_models` | `provider`, `reported_as`, `by`, `sources`, `note` |
| `incident_phases` | `sources` |
| `actors` | `mitre_attack_group`, `misp_galaxy` |
| `models` | `identifiers`, `note` |
| `sources` | `publisher`, `language`, `retrieved` |

First public version of the register (21 Dec 2026).

- **Records:** 894 records in 610 operations, with 1,362 sources and 1,047 screened leads. Organizations, actors, harnesses and models are entities linked by id.
- **Schema version 1:**
  - Every judgement (harness, model, actor type, attacker origin, victim country) records whether a source states it or the register infers it, with confidence, basis and sources.
  - Victims carry a sector from a fixed vocabulary based on the NAICS top-level sectors, with technology split more finely, plus `sector_detail` for the specific wording.
  - Optional fields, filled where reported: autonomy and the attack phases the AI performed, safeguard bypass, agent artifacts, CVEs, ATT&CK and ATLAS techniques, detection, and provider, police and regulator responses.
- **Tools:** `acr validate`, `fmt`, `lint`, `new`, `schema`, `build` (CSV, XLSX, SQLite and a summary) and `viz`.
- **Charts and maps:** `acr viz` draws 30 visuals from the records, including victim and attacker-origin maps, victim sectors, harnesses and models over time, outcomes and field coverage. Each is an SVG, a PNG and a CSV. Every push to `main` that changes the data republishes them to the charts site; pull request runs attach them as an artifact.
