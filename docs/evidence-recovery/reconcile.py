"""Reconcile the mapping audit's 45 gaps to the step export at this review."""

import csv
import subprocess
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "7ec6fac14789fbfda9fc2faae7d5a4321dfc6f49"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    gaps = {r["step"] for r in read(HERE.parent / "mapping-audit/evidence.csv") if not r["checked"]}
    incidents = {ref.split("/")[0] for ref in gaps}
    check((len(gaps), len(incidents)) == (45, 14), "Unexpected audit baseline")
    before, current, retired = {}, set(), set()
    for incident in sorted(incidents):
        path = f"data/incidents/{incident}.yaml"
        original = subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)
        for s in yaml.safe_load(original)["steps"]:
            before[f"{incident}/{s['id']}"] = s
        record = yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))
        current.update(f"{incident}/{s['id']}" for s in record["steps"])
        retired.update(f"{incident}/{sid}" for sid in record.get("retired_step_ids", []))
    check({ref for ref, s in before.items() if not s.get("checked")} == gaps, "Original gaps differ")

    tables = ROOT / "build/csv"
    steps = read(tables / "incident_steps.csv")
    rows = {f"{r['incident']}/{r['step_id']}": r for r in steps}
    check(len(rows) == len(steps) == 7358, "Unexpected or duplicate step IDs")
    check(all(r["checked"] for r in steps), "Empty review date")
    check({k for k, r in rows.items() if r["incident"] in incidents} == current, "Stale export")
    links = [(f"{r['incident']}/{r['step_id']}", r["technique"]) for r in read(tables / "incident_techniques.csv")]
    expected = [(k, t) for k, r in rows.items() if r["techniques"] for t in r["techniques"].split("; ")]
    check(Counter(links) == Counter(expected), "Technique table mismatch")

    ledger = read(HERE / "evidence.csv")
    primary = [r for r in ledger if r["change"] != "split"]
    check(Counter(r["original"] for r in primary) == Counter(gaps), "Each gap needs one primary row")
    joins = {r["original"] for r in ledger if r["change"] == "joined"}
    splits = [r["current"] for r in ledger if r["change"] == "split"]
    check(before.keys() - current == joins <= retired and len(joins) == 2, "Retired IDs")
    check(Counter(splits) == Counter(current - before.keys()) and len(splits) == 7, "New IDs")
    check({r["change"] for r in ledger} == {"reviewed", "joined", "split"}, "Invalid change")
    for r in ledger:
        old, new = r["original"], r["current"]
        check(old in gaps and old.split("/")[0] == new.split("/")[0], f"Invalid reference {old}")
        check((old == new) == (r["change"] == "reviewed"), f"{old} ID continuity")
        check(r["locator"].strip(), f"{old} missing source locator")
        check(r["previous_techniques"] == "; ".join(before[old].get("techniques", [])), f"{old} old mappings")
        for field in ("evidence", "same_as", "sources", "techniques", "tactic", "outcome", "outcome_status", "performer", "checked"):
            key = {"performer": "performed_by", "evidence": "note"}.get(field, field)
            value = rows[new][key]
            check(r[field] == value, f"{new} differs on {field}")

    reviewed = {r["current"] for r in ledger}
    check(reviewed == (gaps - joins) | set(splits), "Unaccounted current observations")
    canonical = {k for k in reviewed if not rows[k]["same_as"]}
    for k in reviewed - canonical:
        target = rows[k]["same_as"]
        check(target in canonical and rows[target]["outcome"] == rows[k]["outcome"], f"{k} repeated action")
    outcomes = Counter(rows[k]["outcome"] for k in canonical)
    check(outcomes == Counter(succeeded=23, blocked=1, failed=1, unknown=23), "Canonical outcomes")
    controls = read(tables / "step_safeguards.csv")
    check(sum(r == {"incident": "C546", "step_id": "step-002", "finding": "reduced_approvals"}
              for r in controls) == 1, "Hermes approval control")
    print(f"{len(gaps)} gaps, {len(reviewed)} current observations, {len(canonical)} after removing repeats.")
    print(f"{len(rows)} dated steps and {len(links)} mappings. Reviewed outcomes after removing repeats: {dict(outcomes)}")


if __name__ == "__main__":
    main()
