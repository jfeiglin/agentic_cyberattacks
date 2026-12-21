"""The world basemap used by the maps: a trimmed copy of Natural Earth admin-0 countries.

The trimmed file is committed (``data/countries.geojson``) so builds never download it.
Refresh it from the official zip with ``acr viz --refresh-basemap <zip>``.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

BASEMAP = Path(__file__).parent / "data" / "countries.geojson"
SOURCE = "Natural Earth 1:50m Cultural Vectors, Admin 0 - Countries (public domain)"
PROJECTION = "EPSG:8857"  # Equal Earth

# Register ISO3 codes that Natural Earth spells differently.
ALIASES = {"XKX": "KOS"}


def make_basemap(zip_path: Path, out: Path = BASEMAP) -> int:
    """Trim a Natural Earth admin-0 zip to one feature per ISO3 code; return the feature count."""
    import geopandas as gpd

    g = gpd.read_file(f"zip://{Path(zip_path).resolve()}")
    iso3 = g["ISO_A3_EH"].where(g["ISO_A3_EH"] != "-99", g["ADM0_A3"])
    g = g.assign(iso3=iso3)
    g = g[g["iso3"] != "ATA"]
    area = g.geometry.to_crs(PROJECTION).area
    largest = g.assign(_area=area).sort_values("_area", ascending=False).drop_duplicates("iso3")
    names = dict(zip(largest["iso3"], largest["NAME"]))
    d = g[["iso3", "geometry"]].dissolve(by="iso3", as_index=False)
    d["name"] = d["iso3"].map(names)
    d = d.sort_values("iso3")[["iso3", "name", "geometry"]]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    d.to_file(out, driver="GeoJSON", COORDINATE_PRECISION=2, RFC7946="YES", WRITE_NAME="NO")
    # Rewrite compactly: one feature per line, no padding.
    doc = json.loads(out.read_text(encoding="utf-8"))
    lines = [json.dumps(f, separators=(",", ":"), ensure_ascii=False) for f in doc["features"]]
    out.write_text('{"type":"FeatureCollection","features":[\n' + ",\n".join(lines) + "\n]}\n", encoding="utf-8")
    return len(d)


@lru_cache(maxsize=1)
def load_basemap():
    """The basemap as a GeoDataFrame in the Equal Earth projection."""
    import geopandas as gpd

    g = gpd.read_file(BASEMAP).to_crs(PROJECTION)
    # Areas are measured on the full outlines; drawing uses a copy simplified to well under a pixel
    # at page width (about 65 km per point), which keeps the SVGs small.
    g["km2"] = g.geometry.area / 1e6
    g["geometry"] = g.geometry.simplify(12_000, preserve_topology=True)
    return g


def basemap_key(iso3: str) -> str:
    return ALIASES.get(iso3, iso3)
