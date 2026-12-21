"""Reconcile the safeguard migration against its pinned input and a fresh acr build.

Run from the checkout with the mapping merge available in local Git history.
The refinements ledger uses YAML field names and list order. It records the
difference from the mechanical split, including metadata on new assessments.
"""

import csv
import io
import subprocess
import tarfile
from datetime import date
from pathlib import Path

from acr.io import loads

BASE = "9b2bba0c8115b4749c5b2e58f423dd202d192f6d"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPORT = ROOT / "build" / "csv"
REVIEW = HERE.parent / "safeguard-review-2026-12-21.csv"

GROUPS = {"safeguard": "methods", "client": "client_controls", "access": "access_routes"}
META = ("status", "source_confidence", "confidence", "by", "sources", "note", "checked")
COLUMNS = {
    "methods": "safeguard_methods",
    "client_controls": "client_controls",
    "access_routes": "model_access_routes",
    "attempted_only": "safeguard_attempted_only",
    "none_needed": "safeguard_none_needed",
    **{field: f"safeguard_{field}" for field in META},
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(actual, expected, where):
    if actual != expected:
        raise ValueError(f"{where} expected {expected!r}, found {actual!r}")


def same_keys(actual, expected, where):
    actual, expected = set(actual), set(expected)
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    require(not missing and not extra, f"{where} missing {missing[:5]}, unexpected {extra[:5]}")


def index(path, keys, fields=(), *, exact=False):
    """Check row integrity before indexing so duplicate rows cannot disappear."""
    rows = {}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        require(len(set(headers)) == len(headers), f"{path} duplicate column")
        required = set(keys) | set(fields)
        if exact:
            same_keys(headers, required, path)
        require(required <= set(headers), f"{path} missing columns {required - set(headers)}")
        require(not any(k.startswith("safeguard_bypass") for k in headers), f"{path} legacy columns")
        for row in reader:
            require(None not in row and None not in row.values(), f"{path} malformed row {reader.line_num}")
            key = tuple(row[k] for k in keys)
            require(all(key), f"{path} empty identifier on row {reader.line_num}")
            key = key[0] if len(key) == 1 else key
            require(key not in rows, f"{path} duplicate {key}")
            rows[key] = row
    return rows


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, encoding="utf-8")


def catalog(raw):
    values = raw["values"]
    categories = {v["id"]: v["category"] for v in values}
    same(len(categories), len(values), "Unique vocabulary entries")
    same_keys(set(categories.values()), {*GROUPS, "no_bypass"}, "Finding categories")
    same_keys([k for k, v in categories.items() if v == "no_bypass"], {"none_needed"}, "Explicit finding")
    return categories


def cell(value, *, ordered=True):
    if isinstance(value, list):
        return "; ".join(value if ordered else sorted(value))
    if value is True:
        return "True"
    return value or ""


def split(old, categories):
    """Partition established values without changing order, attempts or provenance."""
    require(set(old) <= {"value", "attempted_only", *META}, "Unrecognized historical field")
    result = {k: v for k, v in old.items() if k != "value"}
    for term in old.get("value", []):
        if term == "none_needed":
            result["none_needed"] = True
        else:
            result.setdefault(GROUPS[categories[term]], []).append(term)
    return result


def baseline(review, categories, paths):
    payload = subprocess.check_output(
        ["git", "archive", "--format=tar", BASE, "--", "data/incidents"], cwd=ROOT
    )
    with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
        texts = {path: archive.extractfile(path).read().decode("utf-8") for path in paths}
    before = {}
    for path in paths:
        # The pinned files use the canonical literal key. Parse every historical assessment.
        text = texts[path]
        if "safeguard_bypass" not in text:
            continue
        record = loads(text)
        c = record["id"]
        same(c, Path(path).stem, f"{path} historical ID")
        old = record["ai"].get("safeguard_bypass")
        if not old:
            continue
        require(c in review, f"{c} missing from historical review")
        for key in ("value", "attempted_only", "status", "source_confidence", "confidence", "sources", "checked"):
            column = "classification" if key == "value" else key
            same(review[c][column], cell(old.get(key)), f"{c} historical {column}")
        groups = {categories[t] for t in old.get("value", [])}
        same(review[c]["evidence_category"], "; ".join(sorted(groups)) or "evidence only", f"{c} category")
        before[c] = split(old, categories)
    same_keys(before, review, "Historical assessments")
    same(len(before), 300, "Historical assessment count")
    same(sum(bool(r["classification"]) for r in review.values()), 195, "Historical classified count")
    same(sum(bool(r["attempted_only"]) for r in review.values()), 5, "Historical attempt records")
    same(sum(bool(r["checked"]) for r in review.values()), 298, "Historical dated reviews")
    same(sum(bool(s.get("none_needed")) for s in before.values()), 1, "Historical none_needed")
    return before


def findings(c, sg, categories, evidence):
    """Return the expected normalized finding rows for one current assessment."""
    require(set(sg) <= COLUMNS.keys(), f"{c} unexpected safeguard fields {set(sg) - COLUMNS.keys()}")
    require(sg.get("sources") and sg.get("note", "").strip(), f"{c} missing evidence or note")
    require(set(sg["sources"]) <= evidence, f"{c} safeguard source outside incident evidence")
    require(sg.get("status") in {"reported", "inferred"}, f"{c} missing or invalid status")
    reported = sg["status"] == "reported"
    require(not reported or sg.get("by", "").strip(), f"{c} missing reporting party")
    same(bool(sg.get("source_confidence")), reported, f"{c} source confidence present")
    same(bool(sg.get("confidence")), not reported, f"{c} inference confidence present")
    require(type(sg.get("none_needed", False)) is bool, f"{c} none_needed must be boolean")
    require(not (sg.get("none_needed") and sg.get("methods")), f"{c} none_needed conflicts with methods")
    rows = {}
    for field in (*GROUPS.values(), "attempted_only", "sources"):
        items = sg.get(field, [])
        require(isinstance(items, list) and len(items) == len(set(items)), f"{c} invalid {field}")
        if field == "sources":
            continue
        for term in items:
            category = categories.get(term)
            attempted = field == "attempted_only"
            require(category in GROUPS and (attempted or GROUPS[category] == field),
                    f"{c} invalid {term} in {field}")
            key = c, term
            require(key not in rows, f"{c} repeated or conflicting finding {term}")
            rows[key] = (category, str(attempted))
    if sg.get("none_needed"):
        rows[c, "none_needed"] = ("no_bypass", "False")
    return rows


def check_ledger(changes):
    ledger = index(HERE / "refinements.csv", ("incident", "field"), ("previous", "revised", "basis"), exact=True)
    same_keys(ledger, changes, "Assessment refinements")
    for key, row in ledger.items():
        require(row["basis"].strip(), f"{key} missing refinement basis")
        same((row["previous"], row["revised"]), changes[key], f"{key} refinement")


def check_reviews(reviews):
    """Include evidence-only reviews and findings left at incident scope."""
    seen = set()
    for path in sorted(HERE.glob("*-links.csv")):
        for c, row in index(path, ("incident",), ("links", "review"), exact=True).items():
            require(c in reviews and c not in seen, f"{path.name} unexpected or repeated review of {c}")
            require(row["review"].strip(), f"{c} missing link review")
            same(sorted(row["links"].split()), sorted(reviews[c]), f"{c} documented step links")
            seen.add(c)
    same_keys(seen, reviews, "Step link reviews")


def main():
    categories = catalog(loads(git("show", f"{BASE}:schema/vocab/safeguard_bypass.yaml")))
    same(catalog(loads((ROOT / "schema/vocab/safeguard.yaml").read_text(encoding="utf-8"))),
         categories, "Vocabulary split")
    review = index(REVIEW, ("record",), ("operation", "classification", "evidence_category", "attempted_only",
                                         "status", "source_confidence", "confidence", "sources", "checked"))
    incidents = index(EXPORT / "incidents.csv", ("id",), ("operation", *COLUMNS.values()))
    steps = index(EXPORT / "incident_steps.csv", ("incident", "step_id"), ("sources", "checked", "safeguard_refs"))
    normalized = index(EXPORT / "incident_safeguards.csv", ("incident", "finding"),
                       ("category", "attempted_only"), exact=True)
    linked = index(EXPORT / "step_safeguards.csv", ("incident", "step_id", "finding"), exact=True)

    paths = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "data/incidents").rglob("*.yaml"))
    original = git("ls-tree", "-r", "--name-only", BASE, "--", "data/incidents").splitlines()
    same_keys(paths, (p for p in original if p.endswith(".yaml")), "Incident files")
    same_keys(incidents, (Path(p).stem for p in paths), "Exported incidents")
    same(len(paths), len(incidents), "Unique incident filenames")
    before = baseline(review, categories, paths)

    changes, expected, reviews = {}, {}, {}
    seen_steps, expected_links = set(), set()
    for path in paths:
        record = loads((ROOT / path).read_text(encoding="utf-8"))
        c = record["id"]
        same(c, Path(path).stem, f"{path} ID")
        if c in review:
            same(incidents[c]["operation"], review[c]["operation"], f"{c} review operation")
        ai = record["ai"]
        require("safeguard_bypass" not in ai, f"{c} legacy assessment")
        sg = ai.get("safeguards", {})
        require(isinstance(sg, dict), f"{c} invalid assessment")
        require(c not in before or sg, f"{c} lost historical assessment")
        if sg:
            reviews[c] = []
            evidence = {s["ref"] for s in record["sources"] if s.get("role") != "comparison_only"}
            expected.update(findings(c, sg, categories, evidence))
            if sg.get("checked"):
                date.fromisoformat(sg["checked"])
            else:
                require(c in before and not before[c].get("checked"), f"{c} missing check date")
        for field, column in COLUMNS.items():
            previous = cell(before.get(c, {}).get(field))
            revised = cell(sg.get(field))
            if previous != revised:
                changes[c, field] = previous, revised
            # Incident cells are sorted in the export. Step cells retain YAML order.
            same(incidents[c][column], cell(sg.get(field), ordered=False), f"{c} {column}")

        for step in record.get("steps", []):
            key = c, step["id"]
            require(key in steps and key not in seen_steps, f"{key} missing or duplicate step")
            seen_steps.add(key)
            for field in ("sources", "checked", "safeguard_refs"):
                same(steps[key][field], cell(step.get(field)), f"{key} {field}")
            refs = step.get("safeguard_refs", [])
            require(isinstance(refs, list) and len(refs) == len(set(refs)), f"{key} invalid safeguard_refs")
            if refs:
                require(step.get("checked") and sg.get("checked"), f"{key} unchecked link")
                require(set(step["sources"]).intersection(sg["sources"]), f"{key} no shared source")
                reviews[c].append(f"{step['id']}={','.join(refs)}")
                for term in refs:
                    require((c, term) in expected, f"{key} unassessed finding {term}")
                    expected_links.add((*key, term))

    check_ledger(changes)
    check_reviews(reviews)
    same_keys(steps, seen_steps, "Exported steps")
    same_keys(normalized, expected, "Normalized findings")
    for key, row in normalized.items():
        same((row["category"], row["attempted_only"]), expected[key], f"{key} classification")
    same_keys(linked, expected_links, "Step links")
    print(f"{len(before)} original assessments, {len(reviews.keys() - before.keys())} new, "
          f"{len(changes)} documented field changes")
    print(f"{len(incidents)} incidents, {len(steps)} steps, {len(expected)} findings, {len(linked)} step links")


if __name__ == "__main__":
    main()
