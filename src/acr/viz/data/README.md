# Reference data for the visuals

The basemap and technique names are committed so builds never download anything.

## countries.geojson

The world basemap for the maps: one feature per country with `iso3`, `name` and its outline.

- Source: Natural Earth 1:50m Cultural Vectors, Admin 0 – Countries, version 5.1.1
  (https://naciscdn.org/naturalearth/50m/cultural/ne_50m_admin_0_countries.zip,
  sha256 `5fed433373581fa648920435f937d95f2d3c0200e067409c6478dcdf1b853139`).
- Licence: public domain (https://www.naturalearthdata.com/about/terms-of-use/).
- Trimmed by `acr viz --refresh-basemap <zip>` (`src/acr/viz/basemap.py`): the key is `ISO_A3_EH`, or
  `ADM0_A3` where Natural Earth has no ISO code; parts that share a code are merged; Antarctica is dropped;
  coordinates are rounded to 0.01°.
- Natural Earth shows de facto boundaries. Disputed areas follow its defaults; the register makes no claim
  about them.

## Technique labels

Validation and charts share the [pinned catalogs](../../../../schema/mitre/).
The catalogs include active techniques and sub-techniques, with parent names in sub-technique labels.
Adding a mapping to an existing catalog ID needs no label edits.

- [MITRE ATT&CK Enterprise](https://github.com/mitre-attack/attack-stix-data) provides the STIX bundle.
- Licence: ATT&CK is © The MITRE Corporation, reproduced under its terms of use
  (https://attack.mitre.org/resources/legal-and-branding/terms-of-use/).
- [MITRE ATLAS](https://github.com/mitre-atlas/atlas-data/blob/main/dist/v6/ATLAS-2026.11.yaml) labels
  are [© 2021–2026 MITRE](https://github.com/mitre-atlas/atlas-data/blob/main/LICENSE) under the
  [Apache License 2.0](LICENSE-ATLAS).

Download the exact releases listed in [releases.json](../../../../schema/mitre/releases.json).
Reproduce both catalogs with
`uv run python -m acr.taxonomy --attack enterprise-attack-20.1.json --atlas ATLAS-2026.11.yaml`.
Append `--check` to compare with the committed files without writing them.
For a single catalog, `acr viz --refresh-attack-names enterprise-attack-20.1.json` and
`acr viz --refresh-atlas-names ATLAS-2026.11.yaml` call the same importer.
