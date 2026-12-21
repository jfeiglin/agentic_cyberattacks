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

## attack_names.csv

Names of the MITRE ATT&CK Enterprise and ATLAS techniques the register uses (sub-techniques are prefixed with
their parent's name).

- Source: MITRE ATT&CK, `enterprise-attack/enterprise-attack.json` from
  https://github.com/mitre-attack/attack-stix-data.
- Licence: ATT&CK is © The MITRE Corporation, reproduced under its terms of use
  (https://attack.mitre.org/resources/legal-and-branding/terms-of-use/).
- [MITRE ATLAS](https://github.com/mitre-atlas/atlas-data/blob/main/dist/v6/ATLAS-2026.11.yaml) labels
  are [© 2021–2026 MITRE](https://github.com/mitre-atlas/atlas-data/blob/main/LICENSE) under the
  [Apache License 2.0](LICENSE-ATLAS). We select the IDs in use and prefix sub-techniques with their parent names.
- Add new `AML.` labels to the CSV from the ATLAS release above. The Enterprise refresh keeps ATLAS labels
  in use and reports any missing IDs.
- Run `acr viz --refresh-attack-names <enterprise-attack.json>` for Enterprise updates.
  `tests/test_viz.py` fails if a technique in use has no name.
