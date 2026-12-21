# Changelog

Releases are dated tags (`vYYYY.MM.DD`). Each one attaches the built CSV, XLSX and SQLite files and a zip of the charts and maps.

## Unreleased

- Expanded the evidence for existing cases, retaining their IDs, operation groupings and original measurements. The additions include victim and actor assessments, model and harness citations, attack phases, ATT&CK and ATLAS mappings, detection and response, and publication metadata.
- Added version and source columns to the harness and model exports. The coverage chart counts phases with an identified performer. The technique chart also includes actions whose performer is unknown.

First public version of the register (21 Dec 2026).

- **Records:** 894 records in 610 operations, with 1,362 sources and 1,047 screened leads. Organizations, actors, harnesses and models are entities linked by id.
- **Schema version 1:**
  - Every judgement (harness, model, actor type, attacker origin, victim country) records whether a source states it or the register infers it, with confidence, basis and sources.
  - Victims carry a sector from a fixed vocabulary based on the NAICS top-level sectors, with technology split more finely, plus `sector_detail` for the specific wording.
  - Optional fields, filled where reported: autonomy and the attack phases the AI performed, safeguard bypass, agent artifacts, CVEs, ATT&CK and ATLAS techniques, detection, and provider, police and regulator responses.
- **Tools:** `acr validate`, `fmt`, `lint`, `new`, `schema`, `build` (CSV, XLSX, SQLite and a summary) and `viz`.
- **Charts and maps:** `acr viz` draws 30 visuals from the records, including victim and attacker-origin maps, victim sectors, harnesses and models over time, outcomes and field coverage. Each is an SVG, a PNG and a CSV. Every push to `main` that changes the data republishes them to the charts site; pull request runs attach them as an artifact.
