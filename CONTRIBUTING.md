# Contributing

Every change is a pull request. CI checks each one, and a maintainer reviews it against the checklist in the pull request template.

## Setup

You need [uv](https://docs.astral.sh/uv/). Then:

```bash
uv sync
```

Every command below runs as `uv run acr …`:

| Command | What it does |
|---|---|
| `acr new incident --source S123` | Writes `data/incidents/C<next>.yaml` from a template. |
| `acr new source --url URL` | Writes the next source file. It refuses a URL that is already in the register. |
| `acr new lead --url URL` | Writes the next lead file. |
| `acr fmt` | Rewrites every file in canonical form: field order, quoting and layout. |
| `acr validate` | Hard checks: schema, references, vocabularies, ids and file names, parent loops, format. CI fails on any error. |
| `acr lint` | Soft warnings: possible duplicates, weak origin evidence, report month used as activity date. |
| `acr build` | Builds CSV, SQLite, XLSX and a summary into `build/`. |
| `acr viz` | Draws the charts and maps into `build/visuals/` (run with `uv run --extra viz`). |
| `acr schema` | Regenerates `schema/*.schema.json` and `docs/fields.md` after a model or vocabulary change. |

Your editor can check files as you type: each file starts with a `yaml-language-server` line pointing at its JSON Schema. In VS Code, install the Red Hat YAML extension.

## Workflow

1. **New candidate.** Open a "New lead" issue, or run `acr new lead --url …`. It gets an L-number.
2. **Check it** against its original sources, not against summaries or indexes. Record the verdict on the lead: `added`, `duplicate`, `folded_in`, `merged`, `excluded` (with `reason`), `source_unavailable` or `pending`.
3. **Search for an existing record** first: by source URL (`acr new source` will tell you if the URL is known), victim name, actor and dates.
4. **If it's new**, add the sources, then the record, linking existing entities and creating new ones as needed. Set the lead's `records`.
5. **Run** `acr fmt`, `acr validate` and `acr lint`. Explain any lint warning you leave in the pull request.
6. **Open a pull request.** One case or one coherent correction per pull request keeps review manageable.

Corrections work the same way: open a "Correction" issue or go straight to a pull request that cites the source.

## Writing a record

[METHODOLOGY.md](METHODOLOGY.md) says how each field is coded. [docs/fields.md](docs/fields.md) lists every field and allowed value. The essentials:

- **Leave out what you don't know.** A missing field means unknown or not reported. Don't write `unknown`, `N/A` or empty strings unless the field's vocabulary has an explicit value for it.
- **Report, then infer.** Every judgement says how it is known:

  ```yaml
  actor:
    type:
      value: state_linked
      status: reported            # a source says so
      source_confidence: suspected
      by: Microsoft
      sources: [S412]
    origin:
      value: [CHN]
      cues: [language, time_zone] # strongest first
      status: inferred            # we concluded it
      confidence: low
      note: Chinese-language comments and UTC+8 working hours in the operator's notes (S412, figure 3).
  ```

  Use `status: reported` with `source_confidence` (`confirmed`, `assessed`, `suspected` or `claimed`) for what a source states. Use `status: inferred` with `confidence` (`high`, `medium` or `low`) for what we conclude, and add `basis` on inferred model links. Put the evidence in `note`.
- **Quote attributions accurately.** "Likely", "suspected" and "assessed with moderate confidence" are different. Keep the source's wording in `actor.attribution` or the note.
- Cite the source that describes each action in `ai.phases[].sources` and `steps[].sources`. Leave `performed_by` out when a report identifies only the attacker or campaign. Use `both` when the report describes a human and an agent carrying out that step together, including approval at each step.
- Keep detection separate from subsequent investigation and attribution. A victim's country requires evidence about that victim. Explain any inference from the organization's location, and distinguish it from the operator's language or the location of telemetry.
- **Counts go in `quantities`**, one entry per figure, with `unit`, `comparator`, `outcome`, `scope`, `source` and the exact `quote`. Never add up counts with different units. Set `additive: true` only when the count can safely be summed into unique-victim totals.
- **Nest, don't repeat.** A case study inside a campaign gets `parent: C…`. A separate record that overlaps another gets a `relationships` entry.
- **Dates.** `dates.activity` is when the activity happened. A report's publication date goes on the source, and the date it first became public goes in `dates.disclosed`. Never copy the report date into the activity dates.
- **No personal data.** Don't name private individuals, including arrested people. Record arrests as `responses` with a `count`.

## Recording steps

Declare `schema_version: 2` immediately after the incident ID, including when no steps have been identified. The register rejects missing versions, v1 records, duplicate YAML keys and top-level `techniques`. Every step needs a nonblank note and at least one incident evidence source. This also applies to steps awaiting outcome review.

Give each action one entry in `steps`. Add all supported mappings to that entry. Omit `techniques` if none fits. Give a new step the next unused number above all current and retired IDs in this incident. Keep its ID when editing or reordering. Move a removed ID to `retired_step_ids` and check any references to it.

This synthetic example shows a reviewed action whose performer is unknown.

```yaml
steps:
  - id: step-001
    outcome: blocked
    outcome_status: reported
    intervention: model_refusal
    note: The provider documented a refusal for this request. The operator was unidentified.
    sources: [S001]
    checked: 2026-12-21
```

Link each source on the incident and describe its relevance to the action. A comparison source cannot support a reviewed finding. Record `checked` only after checking the step against the evidence. A checked step with a known performer needs `performer_status`. A known outcome needs `outcome_status`. For each inference give the corresponding `*_confidence` and explain the evidence in `note`. For a reported claim use `*_by` and `*_source_confidence` when known. See the [coding rules](METHODOLOGY.md#steps-and-outcomes).

## Model safeguards and access

Use `ai.safeguards` for the assessment and its sources. Keep model methods, client controls and access routes in their own lists. Use `attempted_only` when the report documents only an unsuccessful or undelivered attempt. Reserve `none_needed: true` for positive evidence of compliance without circumvention. See the [classification rules](METHODOLOGY.md#model-safeguards).

Add a finding to `steps[].safeguard_refs` only if the report ties it to the specific step. Give both reviews a date and a common supporting source. Do not infer a model, performer or successful bypass from a tag.

## Entities

Entities have readable ids (slugs): lowercase letters, digits, `-` and `.`. An id never changes once merged. If a name changes, add the old name to `aliases` (`identifiers` for models).

### Organizations (`data/organizations/`)

Victims, AI labs, vendors, agencies and publishers. Create one when a record names the organization. Unnamed victims stay as a `description` on the record.

### Actors (`data/actors/`)

Create an actor for any **named** actor: a vendor or agency designation (APT28, Storm-0940, GTG-1002), a named group or ransomware brand, or a handle a source tracks. Record each vendor's name for it as an alias, with `by`.

Do not create an actor for:

- described actors ("a Chinese-speaking operator");
- report-local labels ("Operator X", "attacker B");
- real people's names;
- organizations whose own agents misbehaved;
- hedged attributions ("possibly", "suspected", "alleged").

In all these cases the record keeps the actor text in `actor.label`.

### Harnesses (`data/harnesses/`)

Agent frameworks and harnesses the attacker ran, or platforms that were targeted. A fork gets its own entity with `derived_from` pointing to the original; the build groups forks under the root as one family. Versions go on the record's link (`ai.harnesses[].version`), not in a new entity. Other tooling (C2 frameworks, scanners, exploit kits) goes in `ai.tools` as text.

### Models (`data/models/<family>/<id>.yaml`)

Models form a tree:

- **`family`** (DeepSeek, Claude, GPT): has a `developer` and no parent.
- **`series`** (DeepSeek Flash): optional grouping, with `parent` pointing to the family.
- **`model`** (DeepSeek V4.1 Flash): a released version, with `parent`.
- **`derivative`** (a modified build of an open-weight model): has `derived_from` and `modification` (`abliterated`, `fine_tuned`, `quantized`, `distilled`, `modified_unspecified`).

Each file lives in the folder of its family; `acr validate` checks this. Link a record to the most specific node the evidence supports. If a source says only "DeepSeek", link the family. Keep the source's exact model string in `reported_as` and any API identifiers on the model's `identifiers`.

### Sources (`data/sources/`)

One file per URL. Run `acr new source --url …`, which refuses known URLs. Use the article headline without bylines or site suffixes. Check the language of the article body. Record the original publication date in `published`, later revisions in `updated` and the day you read it in `retrieved`. Leave dates blank when the page only gives a different kind of date. Set `author_type` and add `archive_url` where possible. Don't commit copies of articles.

## Charts and maps

`acr viz` draws every visual in `src/acr/viz/charts.py` from the same tables as `acr build`. CI attaches the result to every pull request run (artifact `register-build`, folder `visuals/`), so you can see how your change moves the charts. Merges to `main` republish the charts site.

To add a visual:

1. Write a function in `src/acr/viz/tables.py` that returns a `Table`: tidy rows (they become the CSV) and the numbers the subtitle quotes. Count operations unless the field only exists per record, and use the `ai` or `attacker` scope so records without confirmed AI use, and unsanctioned agents where relevant, are left out.
2. Register a `Chart` in `charts.py`, with a title, a subtitle that states the unit and filter, and a draw function. The generic forms (`bar_chart`, `stacked_bar_chart`, `heatmap_chart`, `small_multiples`, `draw_map`) cover most needs.
3. Add a test in `tests/test_viz.py` that checks the table on the synthetic data.

Colours follow fixed rules: categories take palette slots in a fixed order and keep them, unknown or "other" values are grey, and magnitudes use a single-hue ramp. Run `uv run --extra viz acr viz --only <slug>` and look at the PNG before opening the pull request.

When records add a country the basemap spells differently, `tests/test_viz.py` fails. Add an alias in `src/acr/viz/basemap.py`. Both MITRE catalogs already include names for every active technique in the pinned releases. Follow the [catalog update instructions](schema/mitre/README.md) to refresh either framework or check the source digests.

## Victim sectors

Give every victim entry a `sector`: one or more terms from `schema/vocab/sector.yaml` for what the victim does, judged by activity rather than owner. Use more than one term only when the entry covers several sectors. Use `unknown` once you have checked and no source says, `individuals` for people and `decoy` for honeypots. Keep the specific wording in `sector_detail`. `acr lint` lists victims with no sector.

## Changing the schema or a vocabulary

- **Adding a vocabulary value**: edit `schema/vocab/<name>.yaml`, run `acr schema`, and commit the regenerated files.
- **Adding an optional field**: edit `src/acr/models/`, run `acr schema`, and add a test.
- **A breaking change** (renaming or removing a field or value) needs `schema_version` bumped, a script that upgrades every file in the same pull request, and a CHANGELOG entry.

## Releases (maintainers)

Releases are dated tags such as `v2026.12.21`. Pushing a tag runs `.github/workflows/release.yml`, which validates, builds and attaches the CSV, XLSX and SQLite files and a zip of the charts and maps to a GitHub Release. Before tagging, add a CHANGELOG section that summarizes the records added, changed, merged and retracted.
