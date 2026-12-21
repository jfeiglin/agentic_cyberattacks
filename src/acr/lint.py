"""Soft checks: things worth a second look that are not errors. `acr lint` lists them."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit

from .validate import Dataset, iter_references


@dataclass(frozen=True)
class Rule:
    id: str
    description: str


RULES = {
    r.id: r
    for r in [
        Rule("duplicate-source-url", "Two source files have the same URL."),
        Rule("duplicate-citation", "A record cites the same source twice."),
        Rule("activity-is-publication",
             "The activity dates are a single month equal to the primary source's publication month. "
             "Check that the report date was not used as the activity date."),
        Rule("no-dates", "A record has no activity, discovery or disclosure date."),
        Rule("origin-without-cue", "An attacker origin is given with no cue saying what it rests on."),
        Rule("origin-infrastructure-only", "An attacker origin rests only on infrastructure location, which is weak evidence."),
        Rule("inferred-without-basis", "An inferred model link has no confidence or no basis."),
        Rule("unreferenced", "An entity or source that no record refers to."),
        Rule("victim-without-sector", "A victim has no sector, on the entry or on its organization. Use `unknown` once checked."),
        Rule("possible-duplicate", "Two records outside the same operation share a primary source and a victim organization, and are not marked distinct_from."),
    ]
}


@dataclass(frozen=True)
class Warning:
    rule: str
    where: str
    message: str


def _norm_url(url: str) -> str:
    """Scheme, www, trailing slash, fragment and query-parameter order don't make a different page."""
    parts = urlsplit(url.strip())
    host = parts.netloc.lower().removeprefix("www.")
    query = urlencode(sorted(parse_qsl(parts.query, keep_blank_values=True)))
    return f"{host}{parts.path.rstrip('/')}{'?' + query if query else ''}"


def lint(ds: Dataset) -> list[Warning]:
    out: list[Warning] = []
    incidents = [i for i in ds.objects["incident"].values() if i.status not in ("merged", "retracted")]
    sources = ds.objects["source"]

    by_url = defaultdict(list)
    for s in sources.values():
        by_url[_norm_url(s.url)].append(s.id)
    for ids in by_url.values():
        if len(ids) > 1:
            out.append(Warning("duplicate-source-url", ids[0], f"same URL as {', '.join(ids[1:])}"))

    for inc in incidents:
        refs = [s.ref for s in inc.sources]
        for ref in sorted({r for r in refs if refs.count(r) > 1}):
            out.append(Warning("duplicate-citation", inc.id, f"cites {ref} more than once"))

        act = inc.dates.activity
        primary = next((sources.get(s.ref) for s in inc.sources if s.role == "primary"), None)
        if act and primary and primary.published and act.start and act.start == act.end:
            if act.start[:7] == primary.published[:7] and len(act.start) <= 7:
                out.append(Warning("activity-is-publication", inc.id,
                                   f"activity {act.start}, primary source {primary.id} published {primary.published}"))
        if not (act or inc.dates.discovered or inc.dates.disclosed):
            out.append(Warning("no-dates", inc.id, "no activity, discovery or disclosure date"))
        for n, v in enumerate(inc.victims):
            org = ds.objects["organization"].get(v.org) if v.org else None
            if not v.sector and not (org and org.sector):
                out.append(Warning("victim-without-sector", inc.id, f"victim {n + 1} ({v.org or (v.description or '')[:40]}) has no sector"))

        origin = inc.actor.origin
        if origin.value and not origin.cues:
            out.append(Warning("origin-without-cue", inc.id, f"origin {', '.join(origin.value)} has no cue"))
        elif origin.value and set(origin.cues) == {"infrastructure"}:
            out.append(Warning("origin-infrastructure-only", inc.id, f"origin {', '.join(origin.value)} rests on infrastructure only"))

        for m in inc.ai.models:
            if m.status == "inferred" and not (m.confidence and m.basis):
                missing = " and ".join(x for x in ("confidence", "basis") if not getattr(m, x))
                out.append(Warning("inferred-without-basis", inc.id, f"model {m.ref} is inferred with no {missing}"))

    referenced = {(kind, ref) for _, kind, ref, _ in iter_references(ds) if ref}
    for kind in ("organization", "actor", "harness", "model", "source"):
        for oid in ds.objects[kind]:
            if (kind, oid) not in referenced:
                out.append(Warning("unreferenced", oid, f"{kind} {oid} is not referred to by any record"))

    roots = {i.id: ds.root(i.id) for i in incidents}
    seen = defaultdict(list)
    for inc in incidents:
        primary = next((s.ref for s in inc.sources if s.role == "primary"), None)
        for v in inc.victims:
            if v.org and primary:
                seen[(primary, v.org)].append(inc.id)
    distinct = {(i.id, r.record) for i in incidents for r in i.relationships if r.type == "distinct_from"}
    for (primary, org), ids in seen.items():
        if len({roots[i] for i in ids}) > 1 and not all(
            (a, b) in distinct or (b, a) in distinct for a in ids for b in ids if a < b and roots[a] != roots[b]
        ):
            out.append(Warning("possible-duplicate", ids[0],
                               f"{', '.join(ids)} share primary source {primary} and victim {org} but sit in different operations"))
    return out


def summary(warnings: list[Warning]) -> dict[str, int]:
    counts = {rule: 0 for rule in RULES}
    for w in warnings:
        counts[w.rule] += 1
    return counts
