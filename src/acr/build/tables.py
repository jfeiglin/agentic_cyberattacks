"""Flat tables built from the records: one row per entity, join tables, and operations."""

from __future__ import annotations

from collections import Counter, defaultdict

from .. import vocab
from ..models.common import Quantity
from ..models.incident import Artifact, Response, Step, Vulnerability
from ..validate import Dataset

CONFIDENTIALITY_ORDER = ["yes", "potentially", "no", "unknown"]


def _j(values) -> str:
    """Join a collection for a CSV cell: sorted unique values separated by '; '."""
    return "; ".join(sorted({str(v) for v in values if v not in (None, "")}))


def split_cell(cell) -> list[str]:
    """The values of a '; '-joined cell, without empties."""
    return [v for v in str(cell or "").split("; ") if v]


def count_values(rows: list[dict], col: str, *, keep_empty: bool = False) -> Counter:
    """Count each value of a '; '-joined column once per row. With keep_empty, rows with no value count as ''."""
    c: Counter = Counter()
    for r in rows:
        values = split_cell(r.get(col))
        if not values and keep_empty:
            c[""] += 1
        for v in values:
            c[v] += 1
    return c


def harness_root(ds: Dataset, hid: str) -> str:
    harnesses = ds.objects["harness"]
    seen = set()
    while harnesses.get(hid) and harnesses[hid].derived_from and hid not in seen:
        seen.add(hid)
        hid = harnesses[hid].derived_from
    return hid


def incidents(ds: Dataset) -> list[dict]:
    rows = []
    for inc in sorted(ds.objects["incident"].values(), key=lambda i: int(i.id[1:])):
        act = inc.dates.activity
        safeguards = inc.ai.safeguards
        primary = next((s.ref for s in inc.sources if s.role == "primary"), None)
        rows.append(
            {
                "id": inc.id,
                "schema_version": inc.schema_version,
                "title": inc.title,
                "status": inc.status,
                "kind": inc.kind,
                "parent": inc.parent,
                "operation": ds.root(inc.id),
                "activity_start": act.start if act else None,
                "activity_end": act.end if act else None,
                "discovered": inc.dates.discovered,
                "disclosed": inc.dates.disclosed,
                "ai_role": inc.ai.role,
                "autonomy": inc.ai.autonomy,
                "harnesses": _j(h.ref for h in inc.ai.harnesses),
                "harness_families": _j(harness_root(ds, h.ref) for h in inc.ai.harnesses),
                "models": _j(m.ref for m in inc.ai.models),
                "model_families": _j(ds.model_family(m.ref) for m in inc.ai.models),
                "model_families_reported": _j(ds.model_family(m.ref) for m in inc.ai.models if m.status == "reported"),
                "ai_phases": "; ".join(f"{p.phase}:{p.performed_by}" for p in inc.ai.phases),
                "safeguard_methods": _j(safeguards.methods),
                "client_controls": _j(safeguards.client_controls),
                "model_access_routes": _j(safeguards.access_routes),
                "safeguard_attempted_only": _j(safeguards.attempted_only),
                # Only an explicit finding answers whether circumvention was necessary.
                "safeguard_none_needed": safeguards.none_needed or None,
                "initial_access": _j(inc.initial_access),
                "cves": _j(v.cve for v in inc.vulnerabilities),
                "victim_orgs": _j(v.org for v in inc.victims),
                "victim_sectors": _j(incident_sectors(ds, inc)),
                "victim_countries": _j(inc.victim_countries.value),
                "victim_regions": _j(inc.victim_countries.regions),
                "actors": _j(inc.actor.refs),
                "actor_label": inc.actor.label,
                "actor_type": inc.actor.type.value,
                "attacker_origin": _j(inc.actor.origin.value),
                "origin_cues": _j(inc.actor.origin.cues),
                "operator_language": inc.actor.language.value if isinstance(inc.actor.language.value, str) else _j(inc.actor.language.value),
                "confidentiality": inc.outcome.veris.confidentiality.value,
                "integrity": _j(inc.outcome.veris.integrity),
                "availability": _j(inc.outcome.veris.availability),
                "discovery_route": inc.discovery_route,
                "outcome": inc.outcome.summary,
                "summary": inc.summary,
                "primary_source": primary,
                "primary_source_url": ds.objects["source"][primary].url if primary in ds.objects["source"] else None,
                "contained": inc.dates.contained,
                "detection_method": inc.detection.method if inc.detection else None,
                "detection_by": inc.detection.by if inc.detection else None,
                "detection_note": inc.detection.note if inc.detection else None,
                "victim_countries_status": inc.victim_countries.status,
                "actor_type_status": inc.actor.type.status,
                "attacker_origin_status": inc.actor.origin.status,
                "safeguard_status": safeguards.status,
                "safeguard_source_confidence": safeguards.source_confidence,
                "safeguard_confidence": safeguards.confidence,
                "safeguard_by": safeguards.by,
                "safeguard_sources": _j(safeguards.sources),
                "safeguard_note": safeguards.note,
                "safeguard_checked": safeguards.checked,
                "ai_involvement_confidence": inc.ai.involvement_confidence,
            }
        )
    return rows


def victim_sectors(ds: Dataset, v) -> tuple[list[str], str | None]:
    """A victim's sectors and where they come from: the victim entry, else its organization."""
    if v.sector:
        return list(v.sector), "victim"
    org = ds.objects["organization"].get(v.org) if v.org else None
    if org and org.sector:
        return list(org.sector), "organization"
    return [], None


def incident_sectors(ds: Dataset, inc) -> list[str]:
    seen = []
    for v in inc.victims:
        for s in victim_sectors(ds, v)[0]:
            if s not in seen:
                seen.append(s)
    return seen


def join_tables(ds: Dataset) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    catalog = vocab.load("safeguard")
    for inc in ds.objects["incident"].values():
        for h in inc.ai.harnesses:
            out["incident_harnesses"].append({"incident": inc.id, "harness": h.ref, "family": harness_root(ds, h.ref),
                                              "status": h.status, "source_confidence": h.source_confidence,
                                              "version": h.version, "reported_as": h.reported_as, "confidence": h.confidence,
                                              "by": h.by, "sources": _j(h.sources), "note": h.note})
        for m in inc.ai.models:
            out["incident_models"].append({"incident": inc.id, "model": m.ref, "family": ds.model_family(m.ref),
                                           "status": m.status, "source_confidence": m.source_confidence,
                                           "confidence": m.confidence, "basis": m.basis, "role": m.role,
                                           "access_route": m.access_route, "alternative": m.alternative,
                                           "provider": m.provider, "reported_as": m.reported_as, "by": m.by,
                                           "sources": _j(m.sources), "note": m.note})
        for v in inc.victims:
            sectors, origin = victim_sectors(ds, v)
            out["incident_victims"].append({"incident": inc.id, "org": v.org, "description": v.description,
                                            "sector": _j(sectors), "sector_from": origin,
                                            "sector_detail": v.sector_detail or (ds.objects["organization"][v.org].sector_detail
                                                                                 if v.org in ds.objects["organization"] else None),
                                            "role": v.role})
        for sec in incident_sectors(ds, inc):
            out["incident_sectors"].append({"incident": inc.id, "sector": sec})
        for c in inc.victim_countries.value:
            out["incident_countries"].append({"incident": inc.id, "country": c})
        for a in inc.actor.refs:
            out["incident_actors"].append({"incident": inc.id, "actor": a})
        for s in inc.sources:
            out["incident_sources"].append({"incident": inc.id, "source": s.ref, "role": s.role, "section": s.section})
        for q in inc.quantities:
            out["quantities"].append({"incident": inc.id, **q.model_dump(mode="json")})
        for p in inc.ai.phases:
            out["incident_phases"].append({"incident": inc.id, "phase": p.phase, "performed_by": p.performed_by,
                                           "note": p.note, "sources": _j(p.sources)})
        safeguards = inc.ai.safeguards
        for finding in safeguards.established + safeguards.attempted_only:
            out["incident_safeguards"].append({
                "incident": inc.id, "finding": finding, "category": catalog.get(finding).extra["category"],
                "attempted_only": finding in safeguards.attempted_only,
            })
        for index, step in enumerate(inc.steps, start=1):
            # IDs survive reordering. Retain the author's sequence independently of those IDs.
            row = {"incident": inc.id, "step_id": step.id, "step_index": index}
            for key, value in step.model_dump(mode="json", exclude={"id"}).items():
                row[key] = "; ".join(value) if isinstance(value, list) else value
            row["outcome"] = step.outcome or "unknown"
            out["incident_steps"].append(row)
            for tid in step.techniques:
                out["incident_techniques"].append({"incident": inc.id, "step_id": step.id, "technique": tid})
            for finding in step.safeguard_refs:
                out["step_safeguards"].append({"incident": inc.id, "step_id": step.id, "finding": finding})
        for v in inc.vulnerabilities:
            out["incident_vulnerabilities"].append({"incident": inc.id, **v.model_dump(mode="json")})
        for a in inc.ai.artifacts:
            out["incident_artifacts"].append({"incident": inc.id, **a.model_dump(mode="json")})
        for r in inc.responses:
            out["incident_responses"].append({"incident": inc.id, **r.model_dump(mode="json", exclude={"sources"}),
                                              "sources": _j(r.sources)})
    for name, rows in out.items():
        if name == "incident_steps":
            rows.sort(key=lambda r: (int(r["incident"][1:]), r["step_index"]))
        else:
            rows.sort(key=lambda r: (int(r["incident"][1:]), str(list(r.values())[1])))
    return dict(out)


def entities(ds: Dataset) -> dict[str, list[dict]]:
    out = {}
    out["organizations"] = [
        {"id": o.id, "name": o.name, "aliases": _j(o.aliases), "org_type": o.org_type,
         "country": o.country.value if o.country else None, "sector": _j(o.sector), "sector_detail": o.sector_detail, "note": o.note}
        for o in ds.objects["organization"].values()
    ]
    out["actors"] = [
        {"id": a.id, "name": a.name, "aliases": _j(x.name for x in a.aliases), "actor_type": a.actor_type,
         "state_nexus": a.state_nexus.value if a.state_nexus else None, "note": a.note,
         "mitre_attack_group": a.external_ids.mitre_attack_group, "misp_galaxy": a.external_ids.misp_galaxy}
        for a in ds.objects["actor"].values()
    ]
    out["harnesses"] = [
        {"id": h.id, "name": h.name, "family": harness_root(ds, h.id), "category": h.category, "purpose": h.purpose,
         "derived_from": h.derived_from, "maintainer": h.maintainer, "open_source": h.open_source}
        for h in ds.objects["harness"].values()
    ]
    out["models"] = [
        {"id": m.id, "name": m.name, "level": m.level, "family": ds.model_family(m.id), "parent": m.parent,
         "derived_from": m.derived_from, "modification": m.modification, "developer": m.developer, "weights": m.weights,
         "identifiers": _j(m.identifiers), "note": m.note}
        for m in ds.objects["model"].values()
    ]
    out["sources"] = [
        {"id": s.id, "url": s.url, "title": s.title, "author_type": s.author_type, "published": s.published,
         "access": s.access, "note": s.note, "publisher": s.publisher, "language": s.language, "retrieved": s.retrieved}
        for s in sorted(ds.objects["source"].values(), key=lambda s: int(s.id[1:]))
    ]
    out["leads"] = [
        {"id": x.id, "title": x.title, "reported": x.reported, "verdict": x.verdict, "records": _j(x.records),
         "found_via": x.found_via, "reason": x.reason, "checked": x.checked}
        for x in sorted(ds.objects["lead"].values(), key=lambda x: int(x.id[1:]))
    ]
    for rows in out.values():
        if rows and not str(rows[0]["id"])[1:].isdigit():
            rows.sort(key=lambda r: r["id"])
    return out


def operations(ds: Dataset, incident_rows: list[dict] | None = None) -> list[dict]:
    """One row per root record (a record with no parent) and everything under it."""
    incident_rows = incident_rows or incidents(ds)
    members = defaultdict(list)
    for r in incident_rows:
        members[r["operation"]].append(r)
    rows = []
    for op_id in sorted(members, key=lambda i: int(i[1:])):
        ms = members[op_id]
        root = next(r for r in ms if r["id"] == op_id)
        def union(col):
            return _j(v for r in ms for v in (r[col] or "").split("; "))
        starts = [r["activity_start"] for r in ms if r["activity_start"]]
        ends = [r["activity_end"] for r in ms if r["activity_end"]]
        conf = min((r["confidentiality"] for r in ms), key=CONFIDENTIALITY_ORDER.index)
        countries = union("victim_countries")
        rows.append(
            {
                "operation": op_id,
                "title": root["title"],
                "kind": root["kind"],
                "records": len(ms),
                "activity_start": min(starts) if starts else None,
                "activity_end": max(ends) if ends else None,
                "disclosed": min((r["disclosed"] for r in ms if r["disclosed"]), default=None),
                "ai_roles": union("ai_role"),
                "harness_families": union("harness_families"),
                "records_without_harness": sum(1 for r in ms if not r["harnesses"] and r["ai_role"] != "none"),
                "model_families": union("model_families"),
                "model_families_reported": union("model_families_reported"),
                "actor_types": union("actor_type"),
                "attacker_origin": union("attacker_origin"),
                "victim_sectors": union("victim_sectors"),
                "victim_countries": countries,
                "countries": len(countries.split("; ")) if countries else 0,
                "victim_regions": union("victim_regions"),
                "confidentiality": conf,
                "discovery_route": root["discovery_route"],
                "primary_source_url": root["primary_source_url"],
                "root_ai_involvement_confidence": root["ai_involvement_confidence"],
            }
        )
    return rows


# Columns of the tables that can be empty, so an empty table still has a header.
JOIN_COLUMNS = {
    "incident_harnesses": ["incident", "harness", "family", "status", "source_confidence", "version", "reported_as",
                           "confidence", "by", "sources", "note"],
    "incident_models": ["incident", "model", "family", "status", "source_confidence", "confidence", "basis", "role",
                        "access_route", "alternative", "provider", "reported_as", "by", "sources", "note"],
    "incident_victims": ["incident", "org", "description", "sector", "sector_from", "sector_detail", "role"],
    "incident_sectors": ["incident", "sector"],
    "incident_countries": ["incident", "country"],
    "incident_actors": ["incident", "actor"],
    "incident_sources": ["incident", "source", "role", "section"],
    "quantities": ["incident", *Quantity.model_fields],
    "incident_phases": ["incident", "phase", "performed_by", "note", "sources"],
    "incident_safeguards": ["incident", "finding", "category", "attempted_only"],
    "incident_steps": ["incident", "step_id", "step_index", *(k for k in Step.model_fields if k != "id")],
    "incident_techniques": ["incident", "step_id", "technique"],
    "step_safeguards": ["incident", "step_id", "finding"],
    "incident_vulnerabilities": ["incident", *Vulnerability.model_fields],
    "incident_artifacts": ["incident", *Artifact.model_fields],
    "incident_responses": ["incident", *Response.model_fields],
}


def all_tables(ds: Dataset) -> dict[str, list[dict]]:
    inc = incidents(ds)
    tables = {"incidents": inc, "operations": operations(ds, inc)}
    joins = join_tables(ds)
    tables.update({name: joins.get(name, []) for name in JOIN_COLUMNS})
    tables.update(entities(ds))
    return tables


def columns(name: str, rows: list[dict]) -> list[str]:
    if name in JOIN_COLUMNS:
        return JOIN_COLUMNS[name]
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    return cols
