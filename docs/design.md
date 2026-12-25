# Design

Why the register is shaped the way it is. For the fields themselves see [fields.md](fields.md); for how they are coded see [METHODOLOGY.md](../METHODOLOGY.md).

The decisions taken when it was set up are recorded at the end.

## Principles

1. **One YAML file per record, checked against a schema.** Each incident, organization, actor, harness, model, source and lead is a file with a stable id. Pull requests show readable diffs, and CI validates every change.
2. **Store facts, compute rollups.** Operations, country and framework cross-tabs and summary counts are built from the records, never edited by hand.
3. **Entities are linked by id.** Records refer to `artex` or `deepseek-v4.1-flash` instead of repeating names as text. A name is fixed in one place, and questions such as "which records involve any DeepSeek model" become simple queries.
4. **Every judgement says how it is known.** A harness, model, actor type, attacker origin or victim country is either reported by a source or inferred by us, and carries its sources and a note.
5. **The schema follows the reporting.** It holds what a contributor would enter from a report, and nothing else.
6. **Git is the history.** Who changed what and when is in the commits, review happens in pull requests, and releases are tags.

## Format

| Option | Verdict |
|---|---|
| **YAML per record + JSON Schema + build** | **Chosen.** Diffs are readable, nesting and lists are natural, long prose is fine, and CI validates every change. |
| CSV tables | Multi-valued cells come back, and long text and nesting are awkward. Kept as an export. |
| SQLite or Postgres as source of truth | Strong for queries, weak for diffs and review. Kept as an export, browsable with Datasette. |
| STIX 2.1 | Verbose, with no fields for models, harnesses, VERIS or counting rules. Not exported for now. |
| Airtable or Notion | Easy to edit, but no review gate, no schema enforcement and weak history. A form that opens pull requests could be added later. |

Details:

- **Schemas are written once.** The Pydantic models in `src/acr/models/` are the definition. `acr schema` generates the JSON Schema files (for editors and other tools) and `docs/fields.md` from them. CI fails if either is stale.
- **Controlled vocabularies** live in `schema/vocab/*.yaml`, each value with an id, label and description. Adding a value is a one-line pull request.
- **Reading is strict and predictable.** YAML is read with 1.2 rules: only `true` and `false` are booleans, and dates stay strings, so `yes`, `no` and `2026-10` mean what they say.
- **There is one canonical layout.** `acr fmt` writes every file the same way: schema field order, defaults left out, short lists inline, long text as blocks. A diff then shows only real changes, and `acr validate` rejects files that are not in that form.

## Data model

```mermaid
erDiagram
    INCIDENT ||--o{ INCIDENT : "parent / relationships"
    INCIDENT }o--o{ ORGANIZATION : "victims, detection, responses"
    INCIDENT }o--o{ ACTOR : "actor.refs"
    INCIDENT }o--o{ HARNESS : "ai.harnesses (assessed)"
    INCIDENT }o--o{ MODEL : "ai.models (assessed)"
    INCIDENT }o--o{ SOURCE : "sources (with role)"
    LEAD }o--o{ INCIDENT : "verdict → records"
    MODEL }o--o| ORGANIZATION : "developer"
    MODEL |o--o{ MODEL : "parent / derived_from"
    HARNESS |o--o{ HARNESS : "derived_from"
    HARNESS }o--o| ORGANIZATION : "maintainer"
    ACTOR |o--o{ ACTOR : "related"
    SOURCE }o--o| ORGANIZATION : "publisher"
```

Links that carry their own data sit inside the record file instead of in separate join files. An example is a model link with its status, confidence and basis. The build flattens them into join tables (`incident_models`, `incident_harnesses`, …) for SQL users.

### The assessment pattern

Every judgement has the same provenance fields next to its value:

| Field | Meaning |
|---|---|
| `status` | `reported` (a source states it) or `inferred` (we concluded it). |
| `source_confidence` | For reported values: how firmly the source says it (`confirmed`, `assessed`, `suspected`, `claimed`). |
| `confidence` | For inferred values: `high`, `medium` or `low`. |
| `by` | Who asserts it: the victim, an investigator, a government, police. |
| `sources`, `note` | The evidence. |
| `checked` | When the sources were last re-read for this claim. This also records "no claim found as of this date". |

Model links add `basis`, saying what an inference rests on, and `alternative`, for candidates the evidence cannot separate.

**Unknown is the absence of a value.** A field left out means not reported. Vocabularies have an explicit value only where "observed none" or "not applicable" differ from unknown: VERIS integrity and availability have `none_observed`, and operator language has `not_applicable`.

### Records and operations

- **`kind`** has five values: `campaign`, `incident`, `cohort`, `aggregate` and `observation`. Named targets, case studies, downstream victims and manual steps are all incidents. `parent`, `victims[].role` and `ai.role` say what sets them apart.
- **Operations are computed.** An operation is a record with no parent and everything under it. The build takes unions of countries, harnesses, models and origins, the strongest confidentiality outcome, and the actor type of the root.

### Models and harnesses

- **Models** form a tree of family, optional series, model (a released version) and derivative. A derivative is linked to its base by `derived_from` and has a `modification` type. Files live in `data/models/<family>/`, and the family is computed by walking up the tree rather than stored. A record links to the most specific node the evidence supports.
- **Harnesses** are flat, with forks linked to their original by `derived_from`. The build reports the root as the harness family.
- **Versions** of harnesses are text on the link (`ai.harnesses[].version`). Model versions that matter are their own nodes.

### Counts

`quantities` holds every reported figure in one shape: value, comparator, unit, what happened to the items, scope, the source's exact words, the source and its date. Counts are never summed unless marked `additive`, because reports overlap. Money, downtime and people notified use the same shape with the right unit.

## Checks

| Layer | Fails CI? | Examples |
|---|---|---|
| `acr validate` | Yes | Schema and vocabularies; every reference resolves; file name matches id; one primary source per record; no loops in `parent`, model trees or harness forks; model files in their family's folder; canonical layout. |
| `acr lint` | No | Same URL in two sources; activity month equal to the report's publication month; origin with no cue or resting on infrastructure only; inferred model link with no basis; unreferenced entities; possible duplicates. |
| `acr schema --check` | Yes | Generated schema and field reference are up to date. |
| Tests | Yes | Models and YAML round-trips, validation, build, visuals (counting rules, every country on the basemap, deterministic output). |

## Visuals

`acr viz` (`src/acr/viz/`) draws the charts and maps from the same tables as `acr build`, so they can't disagree with the exports; a test checks that its operation counts equal the ones in `summary.md`.

- **One function per visual** in `tables.py` returns the rows behind it, which are also published as CSV. Plotting lives in `render.py`, `maps.py` and `charts.py`.
- **Counting rules** are applied in one place: operations are the default unit; a value counts once per operation; multi-valued counts are never summed; records whose AI role is `unconfirmed` or `none` are left out of AI-use visuals; harness, model, origin and outcome visuals also leave out unsanctioned agents. Each subtitle or note states the unit and what was left out.
- **Output** is an SVG, a 2× PNG and a CSV per visual, plus `index.html`, which inlines the SVGs so each bar, cell, point and country shows its value on hover. Files are deterministic: the footer quotes the commit and its date, not the clock.
- **Maps** use a committed, trimmed Natural Earth 1:50m basemap (`src/acr/viz/data/`) in the Equal Earth projection; countries too small to see are also drawn as dots.
- **Publishing** uses `.github/workflows/pages.yml` to rebuild the atlas and chart files from changes on `main`. Pull requests attach a test build. Releases still attach the standalone chart archive.

### The atlas

`acr viz --site-data` adds three local data files to the gallery. The versioned `dashboard.json` holds the dashboard's sections, sentences and findings. The versioned `atlas.json` includes public records, citations and linked entities. `world.json` holds projected outlines and label points. The web build publishes them with every chart's SVG, PNG and CSV. All application assets, fonts and flags ship with the site.

- **Findings.** Every number on the dashboard is a finding: a list of record IDs and the count of distinct operations among them (`src/acr/viz/dashboard.py`). Selecting it filters the record list by the same IDs, so the two can't disagree.
- **Scope.** Sections about attacks use the attacker scope, which leaves out unsanctioned agents, unconfirmed AI use and manual activity. Unsanctioned agents have their own section. The static victim map includes them, so its counts are higher.
- **Sentences** are written from the counts at build time. Trends compare the last three complete months, by the month an operation was first disclosed. The date shown is the latest disclosure in the register, and its month counts as incomplete.
- **Loading.** The dashboard loads without `atlas.json`, which is fetched when a record or the record list is opened.
- **Records** are indexed for search in the browser. Filters combine values within a field with OR and different fields with AND, before grouping by operation. Month filters accept dates with at least month precision. The finding, filters, search terms and record ID are stored in the URL.
- **Earlier links** to the map, search and network views become record filters. `charts.html` and chart anchors lead to the section that covers the chart (`web/src/anchors.ts`).

## IDs and versions

- **Steps** have permanent IDs scoped to a record. Use the pair `(incident, step_id)` as the key. An optional `same_as` reference points to a canonical occurrence within the operation. `incident_techniques` is derived from the step mappings. The [schema v2 migration](migrations/steps-v2/README.md) explains how the old entries map to these IDs.
- **Record, source and lead ids** (`C`, `S`, `L` plus at least three digits) are permanent, because they are cited publicly. They sort numerically, and `acr new` hands out the next one.
- **Entity ids** are readable slugs. An id is never reused or deleted. A merged record keeps its file with `status: merged` and `merged_into`, and a retracted one keeps it with `status: retracted`. Exports skip both.
- **Dataset releases** are dated tags (`v2026.12.21`) with the built files attached, so anyone can cite "the register as of date X".
- **`schema_version`** is mandatory for incidents. The only accepted value is the integer `2`. The historical migration is available at its original commit. The live reader has no conversion path. New optional fields don't need a version change.

## Not captured yet

These potential additions can be considered when someone needs them.

- Victim size band, and public vs. private.
- Attacker cost: tokens or money spent, where reported.
- Links to vendor IOC files. Indicators are not stored here.
- Cross-references to the AI Incident Database, MITRE ATLAS case studies, VCDB. `external_refs` already allows them.
- A source reliability rating (Admiralty-style).
- Parquet export, and a datasette-lite page next to the charts on GitHub Pages.

## Decisions (December 2026)

| Question | Decision |
|---|---|
| Who edits | Git and pull requests only. A form that opens pull requests may come later. |
| Visibility | Public repository. Copies of articles are never committed; sources carry archive links and checksums. |
| Assessments | On every judgement field. |
| Scope | An ongoing register of agentic intrusions from 2024 onward. |
| Licenses | Data CC BY 4.0, code MIT. |
| Exports | CSV, XLSX and SQLite. No STIX for now. |
