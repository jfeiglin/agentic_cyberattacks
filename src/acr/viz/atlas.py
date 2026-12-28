"""Public, record-level data and Equal Earth shapes for the interactive site."""

from __future__ import annotations

import json
from pathlib import Path

import pycountry

from .. import vocab
from ..build.tables import split_cell
from ..models import Incident
from ..models.common import Assessed
from ..validate import Dataset
from .basemap import ALIASES, load_basemap
from .dashboard import dashboard_data
from .tables import ISO3, country_name

VOCABS = {"role": "ai_role", "sector": "sector", "autonomy": "autonomy", "kind": "kind", "outcome": "step_outcome"}


def _present(**fields) -> dict:
    return {key: value for key, value in fields.items() if value is not None}


def _evidence(claim: Assessed) -> dict:
    return claim.model_dump(include={"status", "source_confidence", "confidence", "note", "sources",
                                     "alternative", "basis", "role"}, exclude_none=True)


def _links(inc: Incident) -> list[dict]:
    # A report-local actor label or an anonymous description cannot identify a shared node.
    links = [_present(type="actor", id=ref, note=inc.actor.attribution, sources=[]) for ref in inc.actor.refs]
    links.extend(_present(type="org", id=v.org, role=v.role, note=v.note, sources=[]) for v in inc.victims if v.org)
    links.extend({"type": "harness", "id": h.ref, **_evidence(h)} for h in inc.ai.harnesses)
    links.extend({"type": "model", "id": m.ref, **_evidence(m)}
                 for m in inc.ai.models if m.basis != "tool_prevalence")
    return links


def _record(ds: Dataset, row: dict, public: set[str]) -> dict:
    inc = ds.objects["incident"][row["id"]]
    activity = inc.dates.activity
    notes = [activity.note if activity else None, inc.dates.note]
    # Keep parent/operation navigation entirely within the public register.
    operation = row["operation"]
    if operation not in public:
        operation = inc.id
        while ds.objects["incident"][operation].parent in public:
            operation = ds.objects["incident"][operation].parent
    return _present(
        id=inc.id, title=inc.title, kind=inc.kind, operation=operation,
        parent=inc.parent if inc.parent in public else None,
        summary=inc.summary or "", outcome=inc.outcome.summary or "",
        outcomes=sorted({s.outcome or "unknown" for s in inc.steps}) or ["unknown"],
        disclosed=inc.dates.disclosed, start=row["activity_start"], end=row["activity_end"],
        dateNote=" ".join(n for n in notes if n) or None,
        role=inc.ai.role, autonomy=inc.ai.autonomy, evidence=inc.ai.evidence or "",
        aiInvolvementConfidence=inc.ai.involvement_confidence,
        countries=split_cell(row["victim_countries"]),
        origins=[c for c in split_cell(row["attacker_origin"]) if ISO3.fullmatch(c)],
        regions=[country_name(r) for r in split_cell(row["victim_regions"])],
        countryEvidence=_evidence(inc.victim_countries), originEvidence=_evidence(inc.actor.origin),
        sectors=split_cell(row["victim_sectors"]), actor=inc.actor.label,
        victims=[ds.objects["organization"][v.org].name if v.org else v.description for v in inc.victims],
        links=_links(inc),
        related=[r.model_dump(exclude_none=True) for r in inc.relationships if r.record in public],
        sources=[_present(id=s.ref, role=s.role, section=s.section) for s in inc.sources],
    )


def _entities(ds: Dataset, tables: dict, records: list[dict]) -> dict:
    """Only expose entities referenced by public links and their family roots."""
    entities = {}
    for kind, table in (("actor", "actors"), ("org", "organizations"), ("model", "models"), ("harness", "harnesses")):
        linked = {link["id"] for rec in records for link in rec["links"] if link["type"] == kind}
        rows = {r["id"]: r for r in tables[table]}
        families = {rows[key]["family"] for key in linked if rows[key].get("family")}
        entities[kind] = {}
        for key in sorted(linked | families):
            obj = ds.objects["organization" if kind == "org" else kind][key]
            if kind == "actor":
                aliases = [a.name for a in obj.aliases]
            else:
                aliases = obj.identifiers if kind == "model" else obj.aliases
            entities[kind][key] = _present(name=obj.name, aliases=aliases, family=rows[key].get("family"))
    return entities


def atlas_data(ds: Dataset, tables: dict, names: dict[str, str], stamp: tuple[str, str]) -> dict:
    """Project validated data onto the web contract without exposing steps or leads."""
    public = {r["id"] for r in tables["incidents"] if r["status"] in ("published", "disputed")}
    records = [_record(ds, row, public) for row in tables["incidents"] if row["id"] in public]
    citations = set()
    countries = dict(names)
    for r in records:
        for code in r["countries"] + r["origins"]:
            countries[code] = country_name(code)
        citations.update(s["id"] for s in r["sources"])
        for claim in (r["countryEvidence"], r["originEvidence"], *r["links"], *r["related"]):
            citations.update(claim["sources"])
    sources = {s["id"]: _present(title=s["title"] or s["id"], url=s["url"], published=s["published"])
               for s in tables["sources"] if s["id"] in citations}
    iso2 = {code: c.alpha_2 for code in countries if (c := pycountry.countries.get(alpha_3=code))}
    if "XKX" in countries:
        iso2["XKX"] = "XK"
    labels = {key: {e.id: e.label for e in vocab.load(name).entries} for key, name in VOCABS.items()}
    labels["outcome"]["unknown"] = "Unknown"
    return {"version": 1, "commit": stamp[0], "date": stamp[1], "records": records,
            "entities": _entities(ds, tables, records), "sources": sources, "countries": countries,
            "iso2": iso2, "labels": labels}


def world_data() -> tuple[dict, dict[str, str]]:
    """Project the static maps' outlines into an SVG viewBox. Render rings with evenodd fill."""
    from .maps import SMALL_KM2, _polygons

    width = 1200
    frame = load_basemap()
    left, bottom, right, top = frame.total_bounds
    scale = width / (right - left)
    aliases = {key: code for code, key in ALIASES.items()}
    shapes, names = [], {}
    for row in frame.itertuples():
        code = aliases.get(row.iso3, row.iso3)
        name = country_name(code)
        names[code] = row.name if name == code else name
        polygons = list(_polygons(row.geometry))
        rings = []
        for poly in polygons:
            for ring in (poly.exterior, *poly.interiors):
                coords = (f"{(x - left) * scale:.2f},{(top - y) * scale:.2f}" for x, y in ring.coords[:-1])
                rings.append("M" + "L".join(coords) + "Z")
        point = max(polygons, key=lambda p: p.area).representative_point()
        shapes.append({"id": code, "path": "".join(rings), "x": round((point.x - left) * scale, 2),
                       "y": round((top - point.y) * scale, 2), "small": row.km2 < SMALL_KM2})
    return {"width": width, "height": round((top - bottom) * scale, 2), "shapes": shapes}, names


def write_site_data(ds: Dataset, tables: dict, out: Path, stamp: tuple[str, str]) -> None:
    world, names = world_data()
    atlas = atlas_data(ds, tables, names, stamp)
    dashboard = dashboard_data(tables, {r["id"]: r["operation"] for r in atlas["records"]}, stamp)
    out.mkdir(parents=True, exist_ok=True)
    for filename, data in (("world.json", world), ("atlas.json", atlas), ("dashboard.json", dashboard)):
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        (out / filename).write_text(text + "\n", encoding="utf-8")
