# Agentic cyberattack register

A public register of cyberattacks in which an AI agent or model carried out intrusion steps: reconnaissance, exploitation, access, data theft. It also covers intrusions where the victim, a government or police said AI tools were used. Every record links to its public sources.

| | |
|---|---|
| Records | 1,379, in 986 operations |
| Sources | 3,070 |
| Leads checked | 1,777 |
| Coverage | 2024 to December 2026, ongoing |

These figures are as of 27 December 2026. The [AI Cyberattack Atlas](https://jfeiglin.github.io/agentic_cyberattacks/) is rebuilt from the data on every change.

The [December 27 review](docs/discovery-2026-12-27.md) links the evidence for 59 new records and eight updates, with decisions on earlier leads.

The [December register sweep](docs/discovery-2026-12-23.md) covers 286 additional records and updates to 548 earlier records.

The [public disclosure supplement](docs/discovery-supplement-2026-12-21.md) covers 22 additional records and updates to 20 earlier records.

The [December discovery review](docs/discovery-2026-12-21.md) explains the additions, possible overlaps and outstanding leads.

The [safeguard migration](docs/safeguard-migration/README.md) separates evidence about model behavior, agent controls, access routes and blocked attempts.

## The atlas

The [dashboard](https://jfeiglin.github.io/agentic_cyberattacks/) answers five questions from the data: what is changing, how attacks work and what stops them, who is hit and by whom, what happens when AI agents go wrong on their own, and what the reports leave out. Select any number to see the records it counts.

[Records](https://jfeiglin.github.io/agentic_cyberattacks/?view=records) is the full list, with search, filters and CSV export. Copy the link to share a selection.

## Charts and maps

[Step outcomes](docs/step-charts/README.md) are shown by tactic, separately for [individual actions](https://jfeiglin.github.io/agentic_cyberattacks/step-outcomes.svg) and [grouped attempts](https://jfeiglin.github.io/agentic_cyberattacks/aggregate-outcomes.svg). [Interventions](https://jfeiglin.github.io/agentic_cyberattacks/step-interventions.svg) show what stopped blocked attempts. The charts report unknowns alongside known counts.

These static charts cover more ground than the dashboard. The victim map below includes cases of unsanctioned agents, which the dashboard counts separately from attacks.

![Where the victims were](https://jfeiglin.github.io/agentic_cyberattacks/victim-map.svg)

![Agentic cyberattack operations per month](https://jfeiglin.github.io/agentic_cyberattacks/operations-by-month.svg)

![Agent harnesses used in attacks](https://jfeiglin.github.io/agentic_cyberattacks/harness-families.svg)

![AI models used in attacks](https://jfeiglin.github.io/agentic_cyberattacks/model-families.svg)

![How AI took part](https://jfeiglin.github.io/agentic_cyberattacks/ai-role.svg)

Each image is also published as PNG, with a CSV of its numbers: replace `.svg` with `.png` or `.csv`. Each release attaches all of them.

## Getting the data

You don't need to install anything to use the data:

- **Built tables**: each [release](../../releases) attaches CSV files, an Excel workbook and a SQLite database.
- **Records**: one YAML file per record under [`data/`](data/). These are the source of truth; everything else is built from them.

To build locally:

```bash
uv sync
```

```bash
uv run acr build
```

This writes `build/csv/`, `build/register.xlsx`, `build/register.sqlite` and `build/summary.md`. To draw the charts and maps as well (they need the `viz` extra: matplotlib and geopandas):

```bash
uv run --extra viz acr viz
```

This writes an SVG, a PNG and a CSV for each visual, plus `index.html`, to `build/visuals/`. To browse the SQLite file in a web UI:

```bash
uvx datasette build/register.sqlite
```

### Run the atlas locally

Use Node 24 and npm alongside uv. From the repository root, run

```bash
uv run --extra viz acr viz --site-data
npm ci --prefix web
npm --prefix web run build
npm --prefix web run preview
```

The production site is in `build/site/`. For live frontend edits use `npm --prefix web run dev`. Rerun the export after data changes and restart the server. The standalone `acr viz` command and chart archive still work with Python alone.

### Main tables

The register accepts incident schema v2 only. Each incident declares `schema_version: 2`. The [mapping audit](docs/mapping-audit/README.md) reports coverage at the audit date. The [follow-up review](docs/evidence-recovery/README.md) accounts for its 45 open observations. All 8,937 current steps have a review date. Outcomes remain unknown for 2,166 of them. The [step review](docs/step-review/README.md) explains how to count actions across records.

| Table | One row per |
|---|---|
| `incidents` | record, with multi-valued fields joined by `; ` |
| `operations` | root record (one with no parent) and everything under it |
| `incident_models`, `incident_harnesses` | link from a record to a model or harness, with how it is known |
| `incident_victims`, `incident_countries`, `incident_actors`, `incident_sources` | link from a record to a victim, country, actor or source |
| `quantities` | reported count: victims, requests, records, money |
| `incident_steps` | recorded action, with its performer, evidence and any known result |
| `incident_safeguards` | finding in one assessment, including its category and whether it was attempted only |
| `step_safeguards` | direct link between a step and a finding in that same record |
| `incident_techniques` | mapping with three columns, `incident`, `step_id` and `technique` |
| `incident_phases`, `incident_vulnerabilities`, `incident_responses`, `incident_artifacts` | agent-specific detail, where reported |
| `organizations`, `actors`, `harnesses`, `models`, `sources`, `leads` | entity |

## Reading the data correctly

- **Count actions in `incident_steps`.** A step can have zero, one or several mappings. Join the two step tables on `(incident, step_id)` and use `step_index` for order. Both tables are in CSV, Excel and SQLite. A result of `unknown` means the YAML omits the outcome. A blank `checked` means the step remains unverified. The [follow-up ledger](docs/evidence-recovery/evidence.csv) links each previously unchecked observation to the evidence and current step ID. For operation summaries, count each directly linked `same_as` group once. Keep aggregates separate.
- **Records nest.** A campaign record holds the source's aggregate findings, and its case studies are child records (`parent`). Count operations, not records, when you want distinct attacks. Campaign totals already include their children, so don't add them up.
- **Victim counts overlap.** Reports from different investigators can describe the same victims. A global unique-victim total cannot be calculated from these records. `quantities[].additive` marks the few counts that may be summed.
- **Confidence in AI involvement.** The `ai_involvement_confidence` column in `incidents` rates the evidence that AI took part. A blank means unrated. The `operations` column `root_ai_involvement_confidence` describes the root record alone. Low-confidence reports remain in the counts.
- **Reported vs. inferred.** Each judgement (harness, model, actor type, attacker origin, victim country) says whether a source states it (`status: reported`) or we inferred it (`status: inferred`, with a `confidence` and `basis`). Filter on `status` when you measure use by model.
- **Unsanctioned agents.** Some records are agents run by AI developers, researchers or users that went beyond their authorization, with no attacker directing the harm (`ai.role: unsanctioned_agent`). Filter them out when you study attacker-driven activity.
- **Attacker origin is a best guess.** `actor.origin.cues` says what it rests on, strongest first. Hosting locations are never read as origin.

[METHODOLOGY.md](METHODOLOGY.md) explains inclusion rules and how each field is coded. [docs/fields.md](docs/fields.md) lists every field and allowed value.

## Repository layout

```
data/
  incidents/C001.yaml …      one file per record
  organizations/ actors/ harnesses/ sources/ leads/
  models/<family>/<id>.yaml  model families, versions and derivatives
schema/                      JSON Schema for each file type, and the controlled vocabularies (vocab/)
schema/mitre/                pinned ATT&CK and ATLAS IDs, tactics, relationships and names
src/acr/                     the `acr` command: validate, lint, build, viz, new, fmt
src/acr/viz/                 charts and maps including the basemap
web/                         dashboard, record list and browser tests
docs/                        field reference and design notes
tests/
```

## Contributing

Edits go through pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md). In short:

```bash
uv run acr new incident --source S123
```

Fill in the file, then run:

```bash
uv run acr fmt && uv run acr validate && uv run acr lint
```

CI runs the same checks on every pull request.

## License and citation

- Data (`data/`, built tables): [CC BY 4.0](LICENSE-DATA).
- Code: [MIT](LICENSE).
- Technique names come from [MITRE ATT&CK](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/) and [MITRE ATLAS](https://github.com/mitre-atlas/atlas-data). The ATLAS labels are © 2021–2026 MITRE and distributed under the [Apache License 2.0](src/acr/viz/data/LICENSE-ATLAS).
- Candidates were found partly through Frank Ully's AI hacking incidents index (ully.com, CC BY 4.0). All register facts come from the original sources.

To cite the register, use [CITATION.cff](CITATION.cff) and name the release you used.
