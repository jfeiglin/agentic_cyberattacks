# Pinned MITRE catalogs

The incident validator and the charts read these four CSV files offline. [releases.json](releases.json)
pins each input by release, URL and SHA-256. The register ships only identifiers, display names,
parent relationships and permitted tactics. The source files remain upstream.

| Framework | Tactics | Active techniques including sub-techniques | Source and license |
|---|---:|---:|---|
| Enterprise ATT&CK 20.1 | 15 | 706 | [MITRE STIX](https://github.com/mitre-attack/attack-stix-data/blob/master/enterprise-attack/enterprise-attack-20.1.json), © The MITRE Corporation, [terms of use](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/) |
| ATLAS 2026.11 | 16 | 235 | [MITRE ATLAS v6](https://github.com/mitre-atlas/atlas-data/blob/main/dist/v6/ATLAS-2026.11.yaml), © 2021–2026 MITRE, [Apache License 2.0](../../src/acr/viz/data/LICENSE-ATLAS) |

The generator excludes revoked and deprecated entries. It resolves Enterprise kill-chain phase names
to tactic IDs and uses ATLAS `achieves` relationships. Sub-techniques include their parent name for
display and inherit the parent's tactics only when the release supplies none of their own. The space-separated
`tactics` column lists valid choices. It does not identify the tactic pursued in a specific incident.

## Reproduce or update

Download the exact files linked in [releases.json](releases.json) and run from the repository root.
Either flag can be used alone to refresh one framework.

```sh
uv run python -m acr.taxonomy --attack enterprise-attack-20.1.json --atlas ATLAS-2026.11.yaml
uv run python -m acr.taxonomy --attack enterprise-attack-20.1.json --atlas ATLAS-2026.11.yaml --check
```

The first command regenerates the CSVs. The second compares them without writing. A different input
digest fails before either catalog is changed.

For a release upgrade, verify the published files, update the version, URL and digest in the manifest,
then regenerate. Check renamed, removed and reassigned IDs against the original case evidence. Refresh
the counts, license information and pinned test expectations, run `uv run acr validate` and
`uv run pytest -q`, and commit the reviewed changes together. Never edit generated CSVs by hand.
