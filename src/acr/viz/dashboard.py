"""The questions, answers and counts behind the site's dashboard.

Every number is a *finding*: a set of record IDs whose ``count`` is the number of distinct
operations among them. The site filters its record list by the same IDs, so a number on the
dashboard always opens exactly the records it counts.

Sections about attacks use the ``attacker`` scope of ``tables.Data``. Agents that acted without
authorization and without an attacker have their own section and are never added to the attacks.
Sentences are written from the counts, so they stay true when the data changes.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable

import pycountry

from ..build.tables import CONFIDENTIALITY_ORDER, split_cell
from . import tables as T

HIGHLIGHT = "artex"
CASES = ("C1031", "C1239", "C1342", "C814")
MONTHS = ("January February March April May June July August September October November December").split()
WINDOW = 12
THE = ("USA", "GBR", "ARE", "NLD", "PHL", "DOM", "COD", "BHS", "MDV")  # named with an article in a sentence

# Plain labels for general readers. Phrases complete "The most common way in was ...".
ACCESS = {
    "exploited_vulnerability": ("Exploited a software flaw", "exploiting a software flaw"),
    "valid_accounts": ("Used a valid login", "using a valid login"),
    "misconfiguration": ("Used an open or misconfigured service", "using an open or misconfigured service"),
    "exposed_credentials": ("Found exposed keys or passwords", "finding exposed keys or passwords"),
    "supply_chain": ("Came through a supplier or dependency", "coming through a supplier or dependency"),
    "prompt_injection": ("Planted instructions for an AI agent", "planting instructions for an AI agent"),
    "phishing": ("Phishing", "phishing"),
    "other": ("Other", "another route"),
}
STAGES = {
    "TA0043": "Scouting targets", "TA0001": "Breaking in", "TA0002": "Running code",
    "TA0006": "Stealing credentials", "TA0007": "Exploring systems", "TA0008": "Moving between systems",
    "TA0009": "Gathering data", "TA0010": "Sending data out", "TA0040": "Causing damage",
}
DAMAGE = [
    ("exposed", "Private data accessed or exposed", "confidentiality", ("yes",)),
    ("software", "Unwanted software installed", "integrity", ("software_installation",)),
    ("interruption", "Service interrupted", "availability", ("interruption",)),
    ("changed", "Data changed", "integrity", ("modify_data",)),
    ("accounts", "Accounts created", "integrity", ("created_account",)),
    ("fraud", "Fraudulent transactions", "integrity", ("fraudulent_transaction",)),
    ("destroyed", "Data or systems destroyed", "availability", ("destruction",)),
]
AGENT_DAMAGE = ("exposed", "changed", "interruption", "destroyed")
BLOCKERS = {
    "security_control": "Security controls", "model_refusal": "The AI model refused",
    "human": "A person stepped in", "provider_control": "The AI provider's safeguards",
    "client_control": "The AI tool's own controls", "unknown": "Not stated",
}
RUNNERS = {
    "ai_developer": "AI developers and evaluators",
    "researcher_or_vendor": "Researchers, vendors and bug-bounty participants",
    "individual_user": "Individual users", "unattributed": "Not stated",
}


class Findings:
    """Named sets of records, counted by operation."""

    def __init__(self, data: T.Data):
        self.operation = {r["id"]: r["operation"] for r in data.inc}
        self.items: dict[str, dict] = {}

    def add(self, key: str, group: str, label: str, records: Iterable[str]) -> str:
        ids = sorted(set(records), key=lambda i: (len(i), i))
        self.items[key] = {"group": group, "label": label, "records": ids,
                           "count": len({self.operation[i] for i in ids})}
        return key

    def count(self, key: str) -> int:
        return self.items[key]["count"] if key in self.items else 0

    def ranked(self, keys: Iterable[str]) -> list[str]:
        return sorted(keys, key=lambda k: (-self.count(k), self.items[k]["label"].lower(), k))


def _upper(text: str) -> str:
    return text[:1].upper() + text[1:]


def _ref(key: str) -> dict:
    return {"finding": key}


def _values(records: list[dict], fn: Callable) -> dict[str, set[str]]:
    out: dict[str, set[str]] = defaultdict(set)
    for r in records:
        for value in fn(r):
            if value:
                out[value].add(r["id"])
    return out


def _known(field: str) -> Callable:
    return lambda r: [v for v in split_cell(r.get(field)) if v != "unknown"]


def trend(values: list[int]) -> str:
    """How a run of counts moved: rose, fell, held or varied."""
    steps = list(zip(values, values[1:]))
    if all(a == b for a, b in steps):
        return "held"
    if all(a <= b for a, b in steps):
        return "rose"
    if all(a >= b for a, b in steps):
        return "fell"
    return "varied"


def _month_name(m: str) -> str:
    return MONTHS[int(m[5:]) - 1]


def _shift(m: str, by: int) -> str:
    n = int(m[:4]) * 12 + int(m[5:7]) - 1 + by
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def _trend_answer(subject: str, keys: list[str], months: list[str], f: Findings) -> list:
    a, b, c = (_ref(k) for k in keys)
    x, y, z = (_month_name(m) for m in months)
    move = trend([f.count(k) for k in keys])
    if move == "held":
        return [f"{subject} held at ", a, f" a month from {x} to {z}."]
    if move == "varied":
        return [f"{subject}: ", a, f" in {x}, ", b, f" in {y} and ", c, f" in {z}."]
    return [f"{subject} {move} from ", a, f" in {x} to ", b, f" in {y} and ", c, f" in {z}."]


def _changing(d: T.Data, f: Findings, date: str) -> dict:
    now = date[:7]
    window = [_shift(now, k) for k in range(1 - WINDOW, 1)]
    by_month: dict[str, dict[bool, set[str]]] = defaultdict(lambda: {True: set(), False: set()})
    for ms in d.op_members("attacker").values():
        m = T.month(d.op_disclosed(ms))
        slot = "undated" if not m else "earlier" if m < window[0] else m
        highlighted = any(HIGHLIGHT in d.harness_families(r) for r in ms)
        by_month[slot][highlighted].update(r["id"] for r in ms)
    # A disclosure cannot postdate the data, but never drop one silently.
    window += sorted(m for m in by_month if m[0] == "2" and m > window[-1])
    name = d.harness_name(HIGHLIGHT)
    rows = []
    for m in window:
        when = f"{_month_name(m)} {m[:4]}"
        both = by_month[m]
        rows.append({"month": m, "partial": m >= now,
                     "total": f.add(f"month:{m}", "First reported", when, both[True] | both[False]),
                     "highlight": f.add(f"month:{m}:{HIGHLIGHT}", "First reported", f"{when}, {name}", both[True]),
                     "other": f.add(f"month:{m}:other", "First reported", f"{when}, other or no tool named",
                                    both[False])})
    note: list = ["Counts the month an attack was first made public, not when it happened. "
                  f"{_month_name(now)} is incomplete."]
    for slot, label, text in (("earlier", f"Before {_month_name(window[0])} {window[0][:4]}", " were reported earlier"),
                              ("undated", "No exact month", " have no exact month")):
        both = by_month[slot]
        key = f.add(f"month:{slot}", "First reported", label, both[True] | both[False])
        if f.count(key):
            note += [" ", _ref(key), text + "."]
    done = [r for r in rows if not r["partial"]][-3:]
    months = [r["month"] for r in done]
    answer = _trend_answer("Newly reported attacks", [r["total"] for r in done], months, f)
    keys = [r["highlight"] for r in done]
    if any(f.count(k) for k in keys):
        answer += [" ", *_trend_answer(f"Those using {name}, an open-source AI hacking tool,", keys, months, f)]
    return {"id": "changing", "question": "What is changing?", "answer": answer,
            "panels": [{"kind": "months", "title": "Attacks by month first reported", "note": note,
                        "highlight": name, "months": rows}]}


def _lead(f: Findings, keys: list[str], known: str, phrase: Callable[[str], str], template: str, where: str) -> list:
    """Name the largest value and the runner-up, or say that they tie."""
    if not keys or not f.count(keys[0]):
        return ["Not known for any attack yet."]
    top, *rest = keys
    if rest and f.count(rest[0]) == f.count(top):
        return [template.format(f"a tie between {phrase(top)} and {phrase(rest[0])}: "), _ref(top),
                " each, of the ", _ref(known), f" attacks {where}."]
    out = [template.format(f"{phrase(top)}: "), _ref(top), " of the ", _ref(known), f" attacks {where}."]
    if rest:
        out += [f" Next was {phrase(rest[0])}, with ", _ref(rest[0]), "."]
    return out


def _damage(d: T.Data, f: Findings, recs: list[dict], prefix: str, group: str) -> dict[str, str]:
    out = {}
    for key, label, column, values in DAMAGE:
        ids = {r["id"] for r in recs if set(values) & set(split_cell(r[column]))}
        if ids:
            out[key] = f.add(f"{prefix}:{key}", group, label, ids)
    return out


def _working(d: T.Data, f: Findings) -> dict:
    recs = d.records("attacker")
    routes = _values(recs, _known("initial_access"))
    known = f.add("access:known", "Way in", "Known", set().union(*routes.values()))
    phrases = {}
    for v, ids in routes.items():
        label, phrases[f"access:{v}"] = ACCESS.get(v, (T.label("initial_access", v),) * 2)
        f.add(f"access:{v}", "Way in", label, ids)
    access = sorted(f.ranked(phrases), key=lambda k: k == "access:other")

    steps = [s for aggregate in (False, True) for _, s in T._outcome_sample(d, aggregate)[0]]
    by_ai = [s for s in steps if s["performed_by"] in ("ai", "both")]
    f.add("ai:any", "Done by AI", "At least one step", (s["incident"] for s in by_ai))
    stages = [f.add(f"ai:{t}", "Done by AI", label, ids) for t, label in STAGES.items()
              if (ids := {s["incident"] for s in by_ai if s["tactic"] == t})]

    damage = _damage(d, f, recs, "damage", "What happened")
    f.add("damage:known", "Data exposure", "Confirmed either way or possible",
          (r["id"] for r in recs if r["confidentiality"] in CONFIDENTIALITY_ORDER[:-1]))

    blocked = [s for s in steps if s.get("outcome") == "blocked"]
    f.add("blocked:any", "Blocked", "At least one step", (s["incident"] for s in blocked))
    blockers = [f.add(f"blocked:{kind}", "Blocked by", label, ids) for kind, label in BLOCKERS.items()
                if (ids := {s["incident"] for s in blocked if (s.get("intervention") or "unknown") == kind})]
    blockers = sorted(f.ranked(blockers), key=lambda k: k == "blocked:unknown")
    exposed = {f.operation[i] for i in f.items.get("damage:exposed", {"records": []})["records"]}
    f.add("blocked:exposed", "Blocked", "At least one step, but private data still accessed or exposed",
          (s["incident"] for s in blocked if f.operation[s["incident"]] in exposed))

    happened: list = ["No damage recorded yet."]
    if "exposed" in damage:
        happened = ["Private data was accessed or exposed in ", _ref("damage:exposed"), " of the ",
                    _ref("damage:known"), " attacks where this is known."]
        if "interruption" in damage:
            happened += [" Service was interrupted in ", _ref("damage:interruption"), "."]
    return {"id": "working", "question": "How do attacks work, and what stops them?", "answer": [], "panels": [
        {"kind": "bars", "title": "How attackers got in",
         "answer": _lead(f, access, known, phrases.get, "The most common way in was {}", "where it is known"),
         "bars": access, "note": ["An attack can have more than one way in."]},
        {"kind": "bars", "title": "What the AI did itself",
         "answer": ["AI is reported carrying out at least one step itself in ", _ref("ai:any"), " of ",
                    _ref("attacks"), " attacks."],
         "bars": stages, "note": ["In rough order of an attack. Many reports don't say who did each step, so these "
                                  "are minimums."]},
        {"kind": "bars", "title": "What happened to victims", "answer": happened,
         "bars": f.ranked(damage.values()), "note": ["Successful attacks may be more likely to be reported."]},
        {"kind": "bars", "title": "What blocked a step",
         "answer": ["At least one step was blocked in ", _ref("blocked:any"), " attacks. Private data was still "
                    "accessed or exposed in ", _ref("blocked:exposed"), " of them."],
         "bars": blockers, "note": ["Blocking one step doesn't mean the whole attack was stopped."]},
    ]}


def _victims(d: T.Data, f: Findings) -> dict:
    recs = d.records("attacker")
    places = {}
    for side, group, fn in (("victim", "Victims in", d.victim_countries), ("origin", "Attackers from", d.origins)):
        found = _values(recs, fn)
        f.add(f"{side}:known", group, "Any known country", set().union(*found.values()))
        places[side] = f.ranked([f.add(f"{side}:{c}", group, T.country_name(c), ids) for c, ids in found.items()])
    sectors = _values(recs, d.sectors)
    f.add("sector:known", "Sector", "Any known sector", set().union(*sectors.values()))
    ranked = f.ranked([f.add(f"sector:{s}", "Sector", d.sector_name(s), ids) for s, ids in sectors.items()])

    language, inferred = set(), set()
    for ms in d.op_members("attacker").values():
        named = [r for r in ms if d.origins(r)]
        if named and {c for r in named for c in split_cell(r["origin_cues"])} == {"language"}:
            language.update(r["id"] for r in named)
        if named and all(r.get("attacker_origin_status") != "reported" for r in named):
            inferred.update(r["id"] for r in named)
    f.add("origin:language", "Attackers from", "Known only from language", language)
    f.add("origin:inferred", "Attackers from", "Inferred, not reported", inferred)

    def name(key: str) -> str:
        return f.items[key]["label"]

    def place(key: str) -> str:
        return ("the " if key.split(":")[1] in THE else "") + name(key)
    where = "where the country is known"
    victims = _lead(f, places["victim"], "victim:known", place, "The country hit most was {}", where)
    origins: list = ["No attacker country is known yet."]
    if places["origin"]:
        origins = ["A country is named for the attacker in only ", _ref("origin:known"), " of ", _ref("attacks"),
                   " attacks. ", f"{_upper(place(places['origin'][0]))} leads with ", _ref(places["origin"][0])]
        if len(places["origin"]) > 1:
            origins += [f", then {place(places['origin'][1])} with ", _ref(places["origin"][1])]
        origins += [". In ", _ref("origin:language"), " attacks the only clue is the attacker's language."]
    return {"id": "victims", "question": "Who is hit, and by whom?", "answer": [], "panels": [
        {"kind": "map", "title": "Where", "layers": [
            {"id": "victim", "label": "Victims", "answer": victims, "places": places["victim"],
             "note": ["Reflects where incidents get reported. An attack can have victims in several countries."]},
            {"id": "origin", "label": "Attackers", "answer": origins, "places": places["origin"],
             "note": ["The country is inferred, not reported, in ", _ref("origin:inferred"), " of these attacks."]},
        ]},
        {"kind": "bars", "title": "Which sectors",
         "answer": _lead(f, ranked, "sector:known", name, "The sector hit most was {}", "where it is known"),
         "bars": ranked[:8], "note": ["The eight largest. An attack can hit several sectors."]},
    ]}


def _agents(d: T.Data, f: Findings) -> dict:
    recs = [r for r in d.records("ai") if r["ai_role"] == "unsanctioned_agent"]
    f.add("agents", "Agents gone wrong", "All cases", (r["id"] for r in recs))
    runners = _values(recs, lambda r: [r["actor_type"] or "unattributed"])
    bars = f.ranked([f.add(f"runner:{k}", "Agent run by", RUNNERS.get(k) or T.label("actor_type", k), ids)
                     for k, ids in runners.items()])
    damage = _damage(d, f, recs, "agent-damage", "Agents gone wrong")
    answer: list = ["In ", _ref("agents"), " cases an AI agent acted without authorization and no attacker was "
                    "directing it."]
    if "destroyed" in damage:
        answer += [" Data or systems were destroyed in ", _ref(damage["destroyed"]), "."]
    by_id = {r["id"]: r for r in recs}
    return {"id": "agents", "question": "What happens when agents go wrong on their own?", "answer": answer, "panels": [
        {"kind": "bars", "title": "Who ran the agent", "bars": bars,
         "note": ["Includes escapes during AI training and testing. Never added to the attack totals."]},
        {"kind": "bars", "title": "What the agent did",
         "bars": f.ranked(damage[k] for k in AGENT_DAMAGE if k in damage),
         "note": ["Only effects the reports confirm. A case can have several."]},
        {"kind": "cases", "title": "Four examples",
         "cases": [{"id": i, "title": by_id[i]["title"], "disclosed": by_id[i]["disclosed"]}
                   for i in CASES if i in by_id]},
    ]}


def _unknown(d: T.Data, f: Findings) -> dict:
    ops = d.op_members("attacker")

    def missing(key: str, label: str, known: Callable) -> str:
        return f.add(f"unknown:{key}", "Not known", label,
                     (r["id"] for ms in ops.values() if not any(known(r) for r in ms) for r in ms))
    did = {i for i in f.items["ai:any"]["records"]}
    did |= {s["incident"] for r in d.records("attacker") for s in d.links["incident_steps"][r["id"]]
            if s["performed_by"] == "human"}
    bars = f.ranked([
        missing("autonomy", "How much a person directed the AI", _known("autonomy")),
        missing("origin", "Which country the attacker was in", d.origins),
        missing("model", "Which AI model was used", d.case_model_families),
        missing("tool", "Which AI tool was used", d.harness_families),
        missing("performer", "Whether AI or a person did each step", lambda r: r["id"] in did),
        missing("access", "How the attacker got in", _known("initial_access")),
        missing("country", "Which country the victim was in", d.victim_countries),
        missing("exposure", "Whether private data was exposed", _known("confidentiality")),
        missing("role", "How the AI was used at all", lambda r: r["ai_role"] != "ai_use_stated_unspecified"),
    ])
    top = f.items[bars[0]]["label"]
    return {"id": "unknown", "question": "What don't we know?",
            "answer": ["Reports often leave out basic facts. The most common gap is " + top[0].lower() + top[1:]
                       + ", missing for ", _ref(bars[0]), " of ", _ref("attacks"), " attacks."],
            "panels": [{"kind": "bars", "title": "Attacks missing each fact", "bars": bars, "of": "attacks",
                        "note": ["The register lists publicly reported cases. It can't show how many attacks go "
                                 "unreported."]}]}


def dashboard_data(tables: dict, public: dict[str, str], stamp: tuple[str, str]) -> dict:
    """Build the dashboard from public records. ``public`` maps each record ID to its operation.

    The date is the latest disclosure, not the commit's: a commit that adds no records must not
    move the date forward or make the last month look complete.
    """
    d = T.Data({**tables, "incidents": [{**r, "operation": public[r["id"]]} for r in tables["incidents"]
                                        if r["id"] in public]})
    date = max((r["disclosed"] for r in d.inc if len(r["disclosed"] or "") == 10), default=stamp[1])
    f = Findings(d)
    f.add("attacks", "Attacks", "All attacks involving AI", (r["id"] for r in d.records("attacker")))
    sections = [_changing(d, f, date), _working(d, f), _victims(d, f), _agents(d, f), _unknown(d, f)]
    codes = {k.split(":")[1] for k in f.items if k.startswith(("victim:", "origin:"))}
    iso2 = {c: p.alpha_2 for c in sorted(codes) if (p := pycountry.countries.get(alpha_3=c))}
    if "XKX" in codes:
        iso2["XKX"] = "XK"
    countries = sum(k.startswith("victim:") and T.ISO3.match(k[7:]) is not None for k in f.items)
    return {"version": 1, "commit": stamp[0], "date": date, "countries": countries, "iso2": iso2,
            "sections": sections, "findings": f.items}
