"""The tidy tables behind each visual.

Every function takes a ``Data`` view of ``acr.build.tables.all_tables`` output and returns a
``Table``: rows (written as the visual's CSV) plus the numbers its subtitle and notes quote.
Nothing here plots, so it can be tested without matplotlib.

Counting rules (README, METHODOLOGY):
- Operations are the default unit. A value counts once per operation, however many of the
  operation's records carry it. Multi-valued counts are never summed into a total.
- Records with ``ai.role`` of ``unconfirmed`` or ``none`` are not evidence of AI use and are
  left out of AI-use visuals (scope ``ai``).
- Visuals about attackers' tooling, origin and outcomes also leave out ``unsanctioned_agent``
  (scope ``attacker``).
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache

import pycountry

from .. import vocab
from ..build.tables import CONFIDENTIALITY_ORDER, count_values, split_cell
from ..taxonomy import get_catalog

AI_EXCLUDED = ("unconfirmed", "none")
NOT_ATTACKER = (*AI_EXCLUDED, "unsanctioned_agent")
ISO3 = re.compile(r"^[A-Z]{3}$")
OTHER = "_other"

# Shorter names than pycountry's official ones.
COUNTRY_NAMES = {
    "USA": "United States", "GBR": "United Kingdom", "KOR": "South Korea", "PRK": "North Korea",
    "RUS": "Russia", "TWN": "Taiwan", "IRN": "Iran", "VNM": "Vietnam", "SYR": "Syria", "LAO": "Laos",
    "BOL": "Bolivia", "VEN": "Venezuela", "TZA": "Tanzania", "MDA": "Moldova", "CZE": "Czechia",
    "XKX": "Kosovo", "KOS": "Kosovo", "HKG": "Hong Kong", "MAC": "Macao", "PSE": "Palestine",
    "TUR": "Türkiye", "ARE": "United Arab Emirates", "COD": "DR Congo", "BRN": "Brunei",
}

ROLE_GROUPS = [
    ("Attacker-operated agent", ("attacker_operated_agent",)),
    ("AI use stated, unspecified", ("ai_use_stated_unspecified",)),
    ("Unsanctioned agent", ("unsanctioned_agent",)),
    ("Victim-side agent or malware", ("manipulated_victim_agent", "runtime_model_malware")),
]

CUE_GROUPS = [
    ("Law enforcement or attribution", ("law_enforcement", "attribution")),
    ("Actor located or identified", ("located_actor", "operator_identified")),
    ("Language", ("language",)),
    ("Other cues", ("suspicion", "time_zone", "infrastructure", "targeting", "tooling", "context")),
]
NO_CUE = "No cue recorded"

VERDICT_GROUPS = [
    ("Added", ("added",)),
    ("Duplicate or merged", ("duplicate", "folded_in", "merged")),
    ("Excluded", ("excluded",)),
    ("Pending", ("pending",)),
    ("Source unavailable", ("source_unavailable",)),
]

PERFORMERS = ["ai", "both", "human"]
SEVERAL = "_several"
NO_MODEL = "_none"
SAFEGUARD_FIELDS = {"safeguard": "safeguard_methods", "client": "client_controls", "access": "model_access_routes"}


@dataclass
class Table:
    rows: list[dict]
    meta: dict = field(default_factory=dict)


# Sector values that say nothing about a real line of business.
SECTOR_NON = ("unknown", "decoy")


def label(vocabulary: str, value: str | None) -> str:
    if not value:
        return "(none)"
    try:
        return vocab.load(vocabulary).get(value).label
    except KeyError:
        return value.replace("_", " ").capitalize()


@lru_cache(maxsize=None)
def country_name(code: str) -> str:
    if code in COUNTRY_NAMES:
        return COUNTRY_NAMES[code]
    c = pycountry.countries.get(alpha_3=code)
    if c is None:
        return label("region", code) if not ISO3.match(code) else code
    return getattr(c, "common_name", None) or c.name


def month(d) -> str | None:
    d = str(d or "")
    return d[:7] if len(d) >= 7 and d[4] == "-" else None


def month_range(months) -> list[str]:
    months = sorted(m for m in months if m)
    if not months:
        return []
    y, m = map(int, months[0].split("-"))
    end = months[-1]
    out = []
    while True:
        cur = f"{y:04d}-{m:02d}"
        out.append(cur)
        if cur >= end:
            return out
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def ranked(counter: Counter, names: dict | None = None) -> list[tuple[str, int]]:
    """Highest count first; ties by name, so the order never depends on input order."""
    names = names or {}
    return sorted(counter.items(), key=lambda kv: (-kv[1], str(names.get(kv[0], kv[0])).lower(), kv[0]))


class Data:
    """Indexes over the built tables, with operation-level counting by scope."""

    def __init__(self, tables: dict[str, list[dict]]):
        self.t = tables
        self.inc = tables["incidents"]
        self.ops = tables["operations"]
        if "incident_steps" not in tables:
            raise ValueError("Visualizations require the v2 incident_steps table")
        if "incident_techniques" not in tables or any(
            set(row) != {"incident", "step_id", "technique"} for row in tables["incident_techniques"]
        ):
            raise ValueError("Expected v2 incident_techniques links with only incident, step_id and technique")
        if any(not {"incident", "step_id", "techniques", "performed_by"} <= row.keys()
               for row in tables["incident_steps"]):
            raise ValueError("Expected v2 incident_steps with incident, step_id, techniques and performed_by")
        self.members: dict[str, list[dict]] = defaultdict(list)
        for r in self.inc:
            if "techniques" in r or type(r.get("schema_version")) is not int or r["schema_version"] != 2:
                raise ValueError("Expected v2 incidents with technique mappings on incident_steps")
            if not {*SAFEGUARD_FIELDS.values(), "safeguard_attempted_only", "safeguard_none_needed",
                    "safeguard_status", "safeguard_sources"} <= r.keys():
                raise ValueError("Expected v2 incidents with separate safeguard, client and access fields")
            self.members[r["operation"]].append(r)
        self.links: dict[str, dict[str, list[dict]]] = {}
        for name in ("incident_harnesses", "incident_models", "incident_countries", "incident_phases",
                     "incident_steps", "incident_responses"):
            idx: dict[str, list[dict]] = defaultdict(list)
            for row in tables.get(name, []):
                idx[row["incident"]].append(row)
            self.links[name] = idx
        self.harness_names = {h["id"]: h["name"] for h in tables.get("harnesses", [])}
        self.model_names = {m["id"]: m["name"] for m in tables.get("models", [])}

    @staticmethod
    def in_scope(r: dict, scope: str) -> bool:
        if scope == "ai":
            return r["ai_role"] not in AI_EXCLUDED
        if scope == "attacker":
            return r["ai_role"] not in NOT_ATTACKER
        return True

    def records(self, scope: str = "all") -> list[dict]:
        return [r for r in self.inc if self.in_scope(r, scope)]

    def op_members(self, scope: str) -> dict[str, list[dict]]:
        out = {}
        for op, ms in self.members.items():
            kept = [r for r in ms if self.in_scope(r, scope)]
            if kept:
                out[op] = kept
        return out

    def op_values(self, scope: str, fn) -> dict[str, set]:
        """For each operation, the union of fn(record) over its in-scope records (empty sets dropped)."""
        out = {}
        for op, ms in self.op_members(scope).items():
            vals = {v for r in ms for v in fn(r) if v}
            if vals:
                out[op] = vals
        return out

    def op_count(self, scope: str, fn) -> Counter:
        c: Counter = Counter()
        for vals in self.op_values(scope, fn).values():
            c.update(vals)
        return c

    def op_disclosed(self, ms: list[dict]) -> str | None:
        return min((r["disclosed"] for r in ms if r["disclosed"]), default=None)

    def scope_meta(self, scope: str) -> dict:
        ops = self.op_members(scope)
        return {"ops_n": len(ops), "records_n": sum(len(v) for v in ops.values()),
                "ops_left_out": len(self.members) - len(ops),
                "records_left_out": len(self.inc) - sum(len(v) for v in ops.values())}

    # Value extractors for op_values.
    def harness_families(self, r):
        return [h["family"] for h in self.links["incident_harnesses"][r["id"]]]

    def model_families(self, r):
        return [m["family"] for m in self.links["incident_models"][r["id"]]]

    def victim_countries(self, r):
        return [c["country"] for c in self.links["incident_countries"][r["id"]]]

    def sectors(self, r):
        return [v for v in split_cell(r.get("victim_sectors")) if v not in SECTOR_NON]

    def sector_name(self, sid: str) -> str:
        return label("sector", sid)

    def origins(self, r):
        return [o for o in split_cell(r["attacker_origin"]) if ISO3.match(o)]

    def harness_name(self, fid: str) -> str:
        return self.harness_names.get(fid, fid)

    def model_name(self, fid: str) -> str:
        return self.model_names.get(fid, fid)

    def case_model_families(self, r) -> set[str]:
        """Families of the record's model links, leaving out tool-prevalence links: those are comparisons, not
        evidence about the case (METHODOLOGY)."""
        return {m["family"] for m in self.links["incident_models"][r["id"]] if m.get("basis") != "tool_prevalence"}


def _fold(ranking: list[tuple[str, int]], top: int) -> tuple[list[str], list[str]]:
    """Split a ranking into the shown keys and the keys folded into Other."""
    keys = [k for k, _ in ranking]
    if len(keys) <= top + 1:
        return keys, []
    return keys[:top], keys[top:]


# --- Overview -------------------------------------------------------------------------------------

def operations_by_month(d: Data) -> Table:
    ops = d.op_members("ai")
    disclosed = Counter()
    activity = Counter()
    for op, ms in ops.items():
        m = month(d.op_disclosed(ms))
        if m:
            disclosed[m] += 1
        a = month(min((r["activity_start"] for r in ms if r["activity_start"]), default=None))
        if a:
            activity[a] += 1
    months = month_range(list(disclosed) + list(activity))
    rows = [{"month": m, "basis": b, "operations": c.get(m, 0)}
            for b, c in (("disclosed", disclosed), ("activity_start", activity)) for m in months]
    return Table(rows, {**d.scope_meta("ai"), "disclosed_n": sum(disclosed.values()),
                        "activity_n": sum(activity.values())})


def cumulative_operations(d: Data) -> Table:
    ops = d.op_members("ai")
    firsts: dict[str, Counter] = {g: Counter() for g, _ in ROLE_GROUPS}
    for op, ms in ops.items():
        for group, roles in ROLE_GROUPS:
            m = month(d.op_disclosed([r for r in ms if r["ai_role"] in roles]))
            if m:
                firsts[group][m] += 1
    months = month_range([m for c in firsts.values() for m in c])
    rows = []
    for group, _ in ROLE_GROUPS:
        total = 0
        for m in months:
            total += firsts[group].get(m, 0)
            rows.append({"month": m, "group": group, "operations": total})
    return Table(rows, {**d.scope_meta("ai"), "totals": {g: sum(c.values()) for g, c in firsts.items()}})


# --- Geography ------------------------------------------------------------------------------------

def victim_countries(d: Data, scope: str = "ai") -> Table:
    counts = d.op_count(scope, d.victim_countries)
    rows = [{"iso3": k, "country": country_name(k), "operations": n}
            for k, n in ranked(counts, {k: country_name(k) for k in counts})]
    return Table(rows, {**d.scope_meta(scope), "ops_with_country": len(d.op_values(scope, d.victim_countries)),
                        "countries_n": len(rows)})


def attacker_origin(d: Data) -> Table:
    order = vocab.load("origin_cue").ids
    group_of = {cue: g for g, cues in CUE_GROUPS for cue in cues}
    per = defaultdict(Counter)  # origin -> cue group -> operations
    region_only = 0
    for op, ms in d.op_members("attacker").items():
        cues_by_origin: dict[str, set] = defaultdict(set)
        any_region = False
        for r in ms:
            values = split_cell(r["attacker_origin"])
            any_region |= any(not ISO3.match(v) for v in values)
            for o in values:
                if ISO3.match(o):
                    cues_by_origin[o].update(split_cell(r["origin_cues"]))
        if not cues_by_origin and any_region:
            region_only += 1
        for o, cues in cues_by_origin.items():
            known = sorted((c for c in cues if c in order), key=order.index)
            per[o][group_of.get(known[0], CUE_GROUPS[-1][0]) if known else NO_CUE] += 1
    totals = Counter({o: sum(c.values()) for o, c in per.items()})
    rows = []
    for o, total in ranked(totals, {k: country_name(k) for k in totals}):
        for g in [g for g, _ in CUE_GROUPS] + [NO_CUE]:
            if per[o].get(g):
                rows.append({"iso3": o, "country": country_name(o), "cue": g, "operations": per[o][g],
                             "total": total})
    return Table(rows, {**d.scope_meta("attacker"), "ops_with_origin": len(d.op_values("attacker", d.origins)),
                        "region_only": region_only, "countries_n": len(totals)})


def origin_to_victim(d: Data, n_origins: int = 8, n_victims: int = 12) -> Table:
    def pairs(r):
        return [(o, v) for o in d.origins(r) for v in d.victim_countries(r)]
    counts = d.op_count("attacker", pairs)
    origins = Counter()
    victims = Counter()
    for (o, v), n in counts.items():
        origins[o] += n
        victims[v] += n
    top_v = [k for k, _ in ranked(victims, {k: country_name(k) for k in victims})][:n_victims]
    within = Counter()
    for (o, v), n in counts.items():
        if v in top_v:
            within[o] += n
    top_o = [k for k, _ in ranked(within, {k: country_name(k) for k in within})][:n_origins]
    rows = [{"origin": o, "origin_name": country_name(o), "victim": v, "victim_name": country_name(v),
             "operations": counts.get((o, v), 0)} for o in top_o for v in top_v]
    return Table(rows, {**d.scope_meta("attacker"), "ops_with_pair": len(d.op_values("attacker", pairs))})


# --- AI and tooling -------------------------------------------------------------------------------

def ai_role(d: Data) -> Table:
    rec = Counter(r["ai_role"] for r in d.inc)
    ops = d.op_count("all", lambda r: [r["ai_role"]])
    order = vocab.load("ai_role").ids
    roles = sorted(set(rec) | set(ops), key=lambda k: (k in AI_EXCLUDED, order.index(k) if k in order else 99, k))
    rows = [{"role": k, "label": label("ai_role", k), "excluded": k in AI_EXCLUDED,
             "records": rec.get(k, 0), "operations": ops.get(k, 0)} for k in roles]
    return Table(rows, {"records_n": len(d.inc), "ops_n": len(d.members)})


def _families_by_status(d: Data, link_table: str, names, top: int, scope: str = "attacker") -> Table:
    status: dict[str, dict[str, str]] = defaultdict(dict)  # op -> family -> reported|inferred
    for op, ms in d.op_members(scope).items():
        for r in ms:
            for link in d.links[link_table][r["id"]]:
                fam = link["family"]
                if status[op].get(fam) != "reported":
                    status[op][fam] = "reported" if link["status"] == "reported" else "inferred"
    totals = Counter()
    split: dict[str, Counter] = defaultdict(Counter)
    for fams in status.values():
        for fam, st in fams.items():
            totals[fam] += 1
            split[fam][st] += 1
    shown, folded = _fold(ranked(totals, {k: names(k) for k in totals}), top)
    rows = []
    for fam in shown:
        for st in ("reported", "inferred"):
            rows.append({"family": fam, "name": names(fam), "status": st, "operations": split[fam].get(st, 0),
                         "total": totals[fam]})
    if folded:
        other_ops = {op for op, fams in status.items() if set(fams) & set(folded)}
        rep = {op for op, fams in status.items() if any(fams.get(f) == "reported" for f in folded)}
        name = f"Other ({len(folded)} families)"
        rows.append({"family": OTHER, "name": name, "status": "reported", "operations": len(rep),
                     "total": len(other_ops)})
        rows.append({"family": OTHER, "name": name, "status": "inferred", "operations": len(other_ops - rep),
                     "total": len(other_ops)})
    return Table(rows, {**d.scope_meta(scope), "ops_with_link": len([s for s in status.values() if s]),
                        "families_n": len(totals), "folded": len(folded),
                        "unsanctioned_ops": len(d.op_members("ai")) - len(d.op_members("attacker"))})


def harness_families(d: Data, top: int = 15) -> Table:
    return _families_by_status(d, "incident_harnesses", d.harness_name, top)


def model_families(d: Data, top: int = 10) -> Table:
    return _families_by_status(d, "incident_models", d.model_name, top)


def harness_by_model(d: Data, n_h: int = 12, n_m: int = 8) -> Table:
    def pairs(r):
        return [(h, m) for h in d.harness_families(r) for m in d.model_families(r)]
    counts = d.op_count("attacker", pairs)
    hs, ms = Counter(), Counter()
    for (h, m), n in counts.items():
        hs[h] += n
        ms[m] += n
    top_m = [k for k, _ in ranked(ms, {k: d.model_name(k) for k in ms})][:n_m]
    within = Counter()
    for (h, m), n in counts.items():
        if m in top_m:
            within[h] += n
    top_h = [k for k, _ in ranked(within, {k: d.harness_name(k) for k in within})][:n_h]
    rows = [{"harness": h, "harness_name": d.harness_name(h), "model": m, "model_name": d.model_name(m),
             "operations": counts.get((h, m), 0)} for h in top_h for m in top_m]
    return Table(rows, {**d.scope_meta("attacker"), "ops_with_pair": len(d.op_values("attacker", pairs))})


def _trends(d: Data, fn, names, top: int, scope: str = "attacker") -> Table:
    first: dict[str, Counter] = defaultdict(Counter)
    totals = Counter()
    for op, ms in d.op_members(scope).items():
        fams = {f for r in ms for f in fn(r)}
        for fam in fams:
            m = month(d.op_disclosed([r for r in ms if fam in fn(r)]))
            totals[fam] += 1
            if m:
                first[fam][m] += 1
    top_keys = [k for k, _ in ranked(totals, {k: names(k) for k in totals})][:top]
    months = month_range([m for k in top_keys for m in first[k]])
    rows = [{"family": k, "name": names(k), "month": m, "operations": first[k].get(m, 0), "total": totals[k]}
            for k in top_keys for m in months]
    return Table(rows, d.scope_meta(scope))


def harness_trends(d: Data, top: int = 8) -> Table:
    return _trends(d, d.harness_families, d.harness_name, top)


def model_trends(d: Data, top: int = 6) -> Table:
    return _trends(d, d.model_families, d.model_name, top)


def ai_phases(d: Data) -> Table:
    seen: dict[tuple[str, str], set] = defaultdict(set)
    records = set()
    unknown_n = 0
    for r in d.records("ai"):
        for p in d.links["incident_phases"][r["id"]]:
            if p["performed_by"] in PERFORMERS:
                seen[(p["phase"], p["performed_by"])].add(r["id"])
                records.add(r["id"])
            else:
                unknown_n += 1
    order = vocab.load("attack_phase").ids
    phases = sorted({ph for ph, _ in seen}, key=lambda k: order.index(k) if k in order else 99)
    rows = [{"phase": ph, "label": label("attack_phase", ph), "performed_by": pb, "records": len(seen[(ph, pb)])}
            for ph in phases for pb in PERFORMERS]
    return Table(rows, {**d.scope_meta("ai"), "records_n": len(records), "unknown_n": unknown_n})


def _method_families(d: Data, recs: list[dict], top: int) -> tuple[dict, list[tuple[str, str]]]:
    """Assign each record to one group, keeping multiple or alternative families together."""
    group = {}
    for r in recs:
        fams = d.case_model_families(r)
        group[r["id"]] = next(iter(fams)) if len(fams) == 1 else SEVERAL if fams else NO_MODEL
    singles = Counter(f for f in group.values() if f not in (SEVERAL, NO_MODEL))
    shown, folded = _fold(ranked(singles, {f: d.model_name(f) for f in singles}), top)
    parts = [(f, d.model_name(f)) for f in shown]
    if folded:
        group = {k: OTHER if f in folded else f for k, f in group.items()}
        parts.append((OTHER, "Other"))
    if SEVERAL in group.values():
        parts.append((SEVERAL, "Several"))
    if NO_MODEL in group.values():
        parts.append((NO_MODEL, "Unlinked"))
    return group, parts


def _safeguards(d: Data, category: str, top: int = 3) -> Table:
    """Count established findings once per record. Attempts and explicit compliance stay in context."""
    catalog = vocab.load("safeguard")
    field = SAFEGUARD_FIELDS[category]
    records = d.records("ai")
    recs = [r for r in records if r[field]]
    counts = count_values(recs, field)
    attempts = [r for r in records if any(catalog.get(k).extra["category"] == category
                                          for k in split_cell(r["safeguard_attempted_only"]))]
    explicit = [r for r in records if r["safeguard_none_needed"] is True]
    group, parts = _method_families(d, recs, top) if category == "safeguard" else ({}, [])
    evidence = defaultdict(Counter)
    operations = defaultdict(set)
    for r in recs:
        for finding in split_cell(r[field]):
            key = finding, group.get(r["id"])
            evidence[key][r["safeguard_status"] or "unspecified"] += 1
            operations[key].add(r["operation"])

    # A parent and child with the same finding can fall in different model groups.
    totals = d.op_count("ai", lambda r: split_cell(r[field]))
    labels = {k: catalog.get(k).label for k in counts}
    rows = []
    for finding, n in ranked(counts, labels):
        for family, name in parts or [(None, None)]:
            values = evidence[finding, family]
            row = {"finding": finding, "label": labels[finding], "category": category}
            if family:
                row.update(family=family, family_name=name)
            row.update(records=values.total(), reported=values["reported"], inferred=values["inferred"],
                       unspecified=values["unspecified"], operations=len(operations[finding, family]),
                       total=n, total_operations=totals[finding])
            rows.append(row)

    def ops(items):
        return len({r["operation"] for r in items})

    known_n = len(recs) + (len(explicit) if category == "safeguard" else 0)
    return Table(rows, {**d.scope_meta("ai"), "category": category, "parts": parts,
                        "finding_n": len(recs), "finding_ops": ops(recs), "unknown_n": len(records) - known_n,
                        "assessed_n": sum(bool(r["safeguard_sources"]) for r in records),
                        "attempted_n": len(attempts), "attempted_ops": ops(attempts),
                        "none_needed_n": len(explicit), "none_needed_ops": ops(explicit)})


def safeguard_methods(d: Data, top: int = 3) -> Table:
    return _safeguards(d, "safeguard", top)


def client_controls(d: Data) -> Table:
    return _safeguards(d, "client")


def model_access_routes(d: Data) -> Table:
    return _safeguards(d, "access")


def attack_names() -> dict[str, str]:
    """Use the same offline ATT&CK and ATLAS releases as step validation."""
    return {tid: technique.name for tid, technique in get_catalog().techniques.items()}


def techniques(d: Data, top: int = 15) -> Table:
    """Count a record once per technique, assigning a performer only when all mapped steps agree.

    Separate actions by different performers do not establish joint performance. Keep these
    records in the unknown segment, including disagreements between known and unknown steps.
    """
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    records_n = 0
    for r in d.records("ai"):
        performers: dict[str, set[str]] = defaultdict(set)
        for step in d.links["incident_steps"][r["id"]]:
            for tid in split_cell(step["techniques"]):
                performers[tid].add(step["performed_by"])
        if performers:
            records_n += 1
        for tid, roles in performers.items():
            role = next(iter(roles)) if len(roles) == 1 else "unknown"
            counts[tid][role if role in PERFORMERS else "unknown"] += 1
    names = attack_names()
    if missing := sorted(counts.keys() - names.keys()):
        raise ValueError("No pinned technique name for " + ", ".join(missing))
    ranking = ranked(Counter({k: v.total() for k, v in counts.items()}))[:top]
    rows = [{"technique": k, "name": names[k], "performed_by": pb, "records": counts[k][pb],
             "total": n} for k, n in ranking for pb in [*PERFORMERS, "unknown"]]
    return Table(rows, {**d.scope_meta("ai"), "records_n": records_n, "techniques_n": len(counts)})


# --- Checked actions and inseparable aggregates ----------------------------------------------------

def _outcome_sample(d: Data, aggregate: bool) -> tuple[list[tuple[str, dict]], dict]:
    """Select observations from the incident view. Each exclusion belongs to one reason."""
    sample = []
    meta = {**d.scope_meta("attacker"), "excluded_scope": 0, "excluded_same_as": 0, "excluded_unchecked": 0}
    for record in d.records():
        for step in d.links["incident_steps"][record["id"]]:
            # The build emits booleans in memory and True/False strings in CSV.
            if (step.get("aggregate") in (True, "True")) != aggregate:
                continue
            if not d.in_scope(record, "attacker"):
                meta["excluded_scope"] += 1
            elif step.get("same_as"):
                meta["excluded_same_as"] += 1
            elif not step.get("checked"):
                meta["excluded_unchecked"] += 1
            else:
                sample.append((record["operation"], step))
    unknown = sum(not s.get("outcome") or s["outcome"] == "unknown" for _, s in sample)
    meta.update(total=len(sample), unknown=unknown, known=len(sample) - unknown,
                operations=len({op for op, _ in sample}))
    return sample, meta


def _tactic_outcomes(d: Data, aggregate: bool) -> Table:
    """Each checked primary observation contributes to one tactic, regardless of mapping count."""
    sample, meta = _outcome_sample(d, aggregate)
    outcomes = vocab.load("step_outcome").ids
    names = {**get_catalog().tactics, "unspecified": "Unspecified"}
    counts: dict[str, Counter] = defaultdict(Counter)
    operations: dict[str, set] = defaultdict(set)
    for op, step in sample:
        tactic = step.get("tactic") or "unspecified"
        result = step.get("outcome") or "unknown"
        if tactic not in names:
            raise ValueError(f"No pinned tactic name for {tactic}")
        if result != "unknown" and result not in outcomes:
            raise ValueError(f"Unknown step outcome {result}")
        counts[tactic][result] += 1
        operations[tactic].add(op)

    rows = []
    for tactic in sorted(counts, key=lambda t: (t == "unspecified", -counts[t].total(), t)):
        c = counts[tactic]
        total = c.total()
        known = total - c["unknown"]
        rows.append({
            "tactic": tactic, "label": names[tactic],
            **{k: c[k] for k in outcomes}, "unknown": c["unknown"],
            "known": known, "total": total, "operations": len(operations[tactic]),
            **{f"{k}_pct": round(100 * c[k] / known, 2) if known else None for k in outcomes},
        })
    return Table(rows, meta)


def step_outcomes(d: Data) -> Table:
    """Results of individual actions by primary tactic, including those with unknown results."""
    return _tactic_outcomes(d, aggregate=False)


def aggregate_outcomes(d: Data) -> Table:
    """Results of inseparable groups by primary tactic. Each group is one observation."""
    return _tactic_outcomes(d, aggregate=True)


def step_interventions(d: Data) -> Table:
    """Types of intervention on blocked observations, keeping the two units separate."""
    rows = {}
    meta = {}
    for group, aggregate in (("individual", False), ("aggregate", True)):
        sample, stats = _outcome_sample(d, aggregate)
        blocked = [(op, s.get("intervention") or "unknown") for op, s in sample if s.get("outcome") == "blocked"]
        counts = Counter(kind for _, kind in blocked)
        stats.update(blocked=len(blocked), blocked_operations=len({op for op, _ in blocked}),
                     unspecified=counts["unknown"])
        meta[f"{group}s"] = stats
        for kind, n in counts.items():
            name = label("intervention", kind) if kind != "unknown" else "Unspecified intervention"
            row = rows.setdefault(kind, {"intervention": kind, "label": name, "individuals": 0, "aggregates": 0,
                                         "individual_operations": 0, "aggregate_operations": 0})
            row[f"{group}s"] = n
            row[f"{group}_operations"] = len({op for op, k in blocked if k == kind})
    return Table(sorted(rows.values(), key=lambda r: (r["intervention"] == "unknown", -r["individuals"],
                                                       -r["aggregates"], r["intervention"])), meta)


# --- Actors, access and outcomes ------------------------------------------------------------------

def actor_types(d: Data) -> Table:
    c = d.op_count("ai", lambda r: [r["actor_type"] or "unattributed"])
    rows = [{"type": k, "label": label("actor_type", k), "operations": n, "muted": k == "unattributed"}
            for k, n in sorted(c.items(), key=lambda kv: (kv[0] == "unattributed", -kv[1], kv[0]))]
    return Table(rows, d.scope_meta("ai"))


def operator_language(d: Data) -> Table:
    unknown = ("unknown", "not_applicable")
    c = d.op_count("attacker", lambda r: [v for v in split_cell(r["operator_language"]) if v not in unknown])
    rows = [{"language": k, "label": label("language", k), "operations": n}
            for k, n in ranked(c, {k: label("language", k) for k in c})]
    known = len(d.op_values("attacker", lambda r: [v for v in split_cell(r["operator_language"]) if v not in unknown]))
    meta = d.scope_meta("attacker")
    return Table(rows, {**meta, "known_ops": known, "unknown_ops": meta["ops_n"] - known})


def initial_access(d: Data) -> Table:
    recs = d.records("ai")
    c = count_values(recs, "initial_access")
    rows = [{"vector": k, "label": label("initial_access", k), "records": n}
            for k, n in sorted(c.items(), key=lambda kv: (kv[0] == "other", -kv[1], kv[0]))]
    return Table(rows, {**d.scope_meta("ai"), "records_n": sum(1 for r in recs if r["initial_access"]),
                        "ai_records": len(recs)})


def outcomes(d: Data) -> Table:
    ops = d.op_members("attacker")
    rows = []
    meta = d.scope_meta("attacker")
    conf = Counter()
    for ms in ops.values():
        known = [r["confidentiality"] for r in ms if r["confidentiality"] not in (None, "unknown")]
        if known:
            conf[min(known, key=CONFIDENTIALITY_ORDER.index)] += 1
    for k in CONFIDENTIALITY_ORDER[:-1]:
        rows.append({"dimension": "confidentiality", "value": k, "label": label("confidentiality", k),
                     "operations": conf.get(k, 0)})
    meta["confidentiality_unknown"] = len(ops) - sum(conf.values())
    for dim, voc in (("integrity", "veris_integrity"), ("availability", "veris_availability")):
        fn = (lambda r, dim=dim: [v for v in split_cell(r[dim]) if v != "unknown"])
        c = d.op_count("attacker", fn)
        order = vocab.load(voc).ids
        for k in sorted(c, key=lambda k: (k == "none_observed", -c[k], order.index(k) if k in order else 99)):
            rows.append({"dimension": dim, "value": k, "label": label(voc, k), "operations": c[k]})
        meta[f"{dim}_unknown"] = len(ops) - len(d.op_values("attacker", fn))
    return Table(rows, meta)


def outcome_by_harness(d: Data, top: int = 10) -> Table:
    cells: dict[str, Counter] = defaultdict(Counter)
    totals = Counter()
    for op, ms in d.op_members("attacker").items():
        for fam in {f for r in ms for f in d.harness_families(r)}:
            with_fam = [r for r in ms if fam in d.harness_families(r)]
            conf = min((r["confidentiality"] or "unknown" for r in with_fam), key=CONFIDENTIALITY_ORDER.index)
            cells[fam][conf] += 1
            totals[fam] += 1
    top_keys = [k for k, _ in ranked(totals, {k: d.harness_name(k) for k in totals})][:top]
    rows = [{"family": k, "name": d.harness_name(k), "confidentiality": c, "label": label("confidentiality", c),
             "operations": cells[k].get(c, 0), "total": totals[k]} for k in top_keys for c in CONFIDENTIALITY_ORDER]
    return Table(rows, d.scope_meta("attacker"))


def responses(d: Data) -> Table:
    by_type: dict[str, list[dict]] = defaultdict(list)
    for r in d.records("all"):
        for resp in d.links["incident_responses"][r["id"]]:
            by_type[resp["type"]].append(resp)
    rows = []
    for k, items in sorted(by_type.items(), key=lambda kv: (-len(kv[1]), label("response_type", kv[0]))):
        countries = Counter(i["country"] for i in items if i.get("country"))
        rows.append({"type": k, "label": label("response_type", k), "responses": len(items),
                     "records": len({i["incident"] for i in items}),
                     "people": sum(int(i["count"]) for i in items if i.get("count")) if k in ("arrest", "indictment", "conviction") else None,
                     "countries": "; ".join(f"{country_name(c)} ({n})" for c, n in ranked(countries, {c: country_name(c) for c in countries}))})
    return Table(rows, {"responses_n": sum(len(v) for v in by_type.values()),
                        "records_n": len({i["incident"] for v in by_type.values() for i in v})})


# --- Evidence and process -------------------------------------------------------------------------

def discovery_routes(d: Data) -> Table:
    recs = d.records("ai")
    c = Counter(r["discovery_route"] for r in recs if r["discovery_route"])
    rows = [{"route": k, "label": label("discovery_route", k), "records": n}
            for k, n in sorted(c.items(), key=lambda kv: (kv[0] == "other", -kv[1], kv[0]))]
    return Table(rows, {**d.scope_meta("ai"), "records_n": len(recs), "unrecorded": len(recs) - sum(c.values())})


def source_authors(d: Data) -> Table:
    c = Counter(s["author_type"] or "other" for s in d.t.get("sources", []))
    rows = [{"author_type": k, "label": label("author_type", k), "sources": n}
            for k, n in sorted(c.items(), key=lambda kv: (kv[0] == "other", -kv[1], kv[0]))]
    return Table(rows, {"sources_n": sum(c.values())})


def lead_verdicts(d: Data) -> Table:
    group_of = {v: g for g, vs in VERDICT_GROUPS for v in vs}
    per: dict[str, Counter] = defaultdict(Counter)
    undated = 0
    for lead in d.t.get("leads", []):
        m = month(lead["reported"])
        if not m:
            undated += 1
            continue
        per[m][group_of.get(lead["verdict"], "Pending")] += 1
    months = month_range(list(per))
    rows = [{"month": m, "verdict": g, "leads": per[m].get(g, 0)} for m in months for g, _ in VERDICT_GROUPS]
    total = Counter()
    for c in per.values():
        total.update(c)
    return Table(rows, {"leads_n": len(d.t.get("leads", [])), "undated": undated, "totals": dict(total)})


COVERAGE_FIELDS = [
    ("Disclosure date", lambda r: bool(r["disclosed"])),
    ("Activity date", lambda r: bool(r["activity_start"] or r["activity_end"])),
    ("Victim country or region", lambda r: bool(r["victim_countries"] or r["victim_regions"])),
    ("Victim sector", lambda r: bool([v for v in split_cell(r.get("victim_sectors")) if v != "unknown"])),
    ("Confidentiality outcome", lambda r: r["confidentiality"] not in (None, "unknown")),
    ("Discovery route", lambda r: r["discovery_route"] not in (None, "other")),
    ("Harness", lambda r: bool(r["harnesses"])),
    ("Model", lambda r: bool(r["models"])),
    ("Model safeguard method or explicit compliance", lambda r: bool(r["safeguard_methods"] or r["safeguard_none_needed"])),
    ("Client control change", lambda r: bool(r["client_controls"])),
    ("Model access route", lambda r: bool(r["model_access_routes"])),
    ("Integrity outcome", lambda r: bool([v for v in split_cell(r["integrity"]) if v != "unknown"])),
    ("Actor type", lambda r: r["actor_type"] not in (None, "unattributed")),
    ("Attacker origin", lambda r: bool(r["attacker_origin"])),
    ("Operator language", lambda r: r["operator_language"] not in (None, "", "unknown")),
    ("Availability outcome", lambda r: bool([v for v in split_cell(r["availability"]) if v != "unknown"])),
    ("Initial access", lambda r: bool(r["initial_access"])),
    ("Attack phase and performer", lambda r: any(p.rsplit(":", 1)[-1] in PERFORMERS for p in split_cell(r["ai_phases"]))),
    ("Autonomy", lambda r: r["autonomy"] not in (None, "unknown")),
]


# --- Victims ---------------------------------------------------------------------------------------

def victim_sectors(d: Data) -> Table:
    """Operations per victim sector. Sector checked but not stated (unknown) and decoys go last, muted."""
    def all_sectors(r):
        return split_cell(r.get("victim_sectors"))
    counts = d.op_count("ai", all_sectors)
    real = ranked(Counter({k: n for k, n in counts.items() if k not in SECTOR_NON}),
                  {k: d.sector_name(k) for k in counts})
    tail = [(k, counts[k]) for k in SECTOR_NON if counts.get(k)]
    rows = [{"sector": k, "label": d.sector_name(k), "operations": n, "muted": k in SECTOR_NON} for k, n in real + tail]
    ops = d.op_members("ai")
    with_sector = len(d.op_values("ai", d.sectors))
    assessed = len(d.op_values("ai", all_sectors))
    return Table(rows, {**d.scope_meta("ai"), "ops_with_sector": with_sector,
                        "ops_unassessed": len(ops) - assessed, "sectors_n": len(real)})


def _cross(d: Data, scope: str, fa, fb, name_a, name_b, n_a: int, n_b: int, keys=("a", "b")) -> Table:
    """Operations linking a value of fa (rows) to a value of fb (columns) in the same record."""
    def pairs(r):
        return [(a, b) for a in fa(r) for b in fb(r)]
    counts = d.op_count(scope, pairs)
    bs = Counter()
    for (a, b), n in counts.items():
        bs[b] += n
    top_b = [k for k, _ in ranked(bs, {k: name_b(k) for k in bs})][:n_b]
    within = Counter()
    for (a, b), n in counts.items():
        if b in top_b:
            within[a] += n
    top_a = [k for k, _ in ranked(within, {k: name_a(k) for k in within})][:n_a]
    ka, kb = keys
    rows = [{ka: a, f"{ka}_name": name_a(a), kb: b, f"{kb}_name": name_b(b), "operations": counts.get((a, b), 0)}
            for a in top_a for b in top_b]
    return Table(rows, {**d.scope_meta(scope), "ops_with_pair": len(d.op_values(scope, pairs))})


def sector_by_country(d: Data, n_s: int = 12, n_c: int = 12) -> Table:
    return _cross(d, "ai", d.sectors, d.victim_countries, d.sector_name, country_name, n_s, n_c,
                  keys=("sector", "country"))


def sector_by_harness(d: Data, n_s: int = 12, n_h: int = 10) -> Table:
    return _cross(d, "attacker", d.sectors, d.harness_families, d.sector_name, d.harness_name, n_s, n_h,
                  keys=("sector", "harness"))


def sector_trends(d: Data, top: int = 8) -> Table:
    return _trends(d, d.sectors, d.sector_name, top, scope="ai")


def field_coverage(d: Data) -> Table:
    recs = d.records("ai")
    rows = []
    for name, known in COVERAGE_FIELDS:
        n = sum(1 for r in recs if known(r))
        rows.append({"field": name, "known": n, "records": len(recs),
                     "share": round(n / len(recs), 4) if recs else 0.0})
    rows.sort(key=lambda r: (-r["share"], r["field"]))
    return Table(rows, {**d.scope_meta("ai"), "records_n": len(recs)})


def headline(d: Data) -> dict:
    ai_ops = d.op_members("ai")
    return {
        "records": len(d.inc),
        "operations": len(d.members),
        "ai_operations": len(ai_ops),
        "victim_countries": len({c for vals in d.op_values("ai", d.victim_countries).values() for c in vals}),
        "harness_families": len({f for vals in d.op_values("attacker", d.harness_families).values() for f in vals}),
        "model_families": len({f for vals in d.op_values("attacker", d.model_families).values() for f in vals}),
        "sources": len(d.t.get("sources", [])),
        "leads": len(d.t.get("leads", [])),
    }
