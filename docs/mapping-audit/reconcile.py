"""Check the mapping audit against a CSV build at the audited revision."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPORT = HERE.parents[1] / "build" / "csv"


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def counts(steps):
    links = [tid for ids in steps.values() for tid in ids]
    return len(steps), sum(t.startswith("T") for t in links), sum(t.startswith("AML.") for t in links)


def totals(row):
    return tuple(int(row[k]) for k in ("steps", "attack_links", "atlas_links"))


def main():
    # The previous review records one row for each mapping, including joined steps.
    before = defaultdict(lambda: defaultdict(set))
    for ledger in sorted((HERE.parent / "step-review").glob("batch-??.csv")):
        for r in read(ledger):
            c, step = r["step"].split("/")
            before[c][step].add(r["technique"])

    operations = {r["id"]: r["operation"] for r in read(EXPORT / "incidents.csv")}
    exported = defaultdict(dict)
    evidence, rows = {}, {}
    for r in read(EXPORT / "incident_steps.csv"):
        c, step = r["incident"], r["step_id"]
        require(step not in exported[c], f"{c}/{step} duplicate step")
        exported[c][step] = set(filter(None, r["techniques"].split("; ")))
        rows[c, step] = r
        evidence[c, step] = set(r["sources"].split("; "))
    pairs = [(r["incident"], r["step_id"], r["technique"])
             for r in read(EXPORT / "incident_techniques.csv")]
    expected = {(c, s, t) for c, actions in exported.items() for s, ids in actions.items() for t in ids}
    require(len(pairs) == len(expected) and set(pairs) == expected, "Mapping table mismatch")

    assignments, batches = {}, {}
    for row in read(HERE / "register.csv"):
        c, op, batch = row["incident"], row["operation"], row["batch"]
        require(c not in assignments and operations[c] == op, f"{c} register mismatch")
        require(batches.setdefault(op, batch) == batch, f"{op} split between batches")
        require(totals(row) == counts(before[c]), f"{c} original counts disagree")
        assignments[c] = batch
    require(assignments.keys() == operations.keys(), "Incident register mismatch")
    require(before.keys() <= assignments.keys() and exported.keys() <= assignments.keys(),
            "Unregistered incident in steps")

    seen, edits, changes = set(), set(), Counter()
    for batch in sorted(set(assignments.values())):
        for r in read(HERE / f"{batch.lower()}-changes.csv"):
            c, step = r["step"].split("/")
            kind = r["change"]
            require(batch == assignments[c] and (c, step) not in edits, f"Wrong or repeated edit {c}/{step}")
            require(r["basis"].strip() and r["sources"].strip(), f"Missing evidence for {c}/{step}")
            target = step
            if kind == "JOIN":
                incident, target = r["basis"].split()[0].split("/")
                require(incident == c and step not in exported[c], f"{c}/{step} invalid join")
            else:
                require(r["tactic"] == rows[c, step]["tactic"], f"{c}/{step} tactic mismatch")
            require(set(r["sources"].split()) <= evidence[c, target], f"{c}/{step} evidence not cited")
            require((kind == "NEW") == (step not in before[c]), f"{c}/{step} step ID mismatch")
            require(set(r["previous"].split()) == before[c].get(step, set()), f"{c}/{step} before mismatch")
            result = set(r["techniques"].split())
            if kind == "JOIN":
                require(not result and before[c][step] <= exported[c][target], f"{c}/{step} lost mapping")
                del before[c][step]
                edits.add((c, step))
                changes[kind] += 1
                continue
            require(kind in {"NEW", "MAP", "DROP"} and (kind == "DROP") == (not result),
                    f"{c}/{step} invalid change type")
            require(result == exported[c][step], f"{c}/{step} after mismatch")
            before[c][step] = result
            edits.add((c, step))
            changes[kind] += 1

        edited = {c for c, _ in edits}
        for r in read(HERE / f"{batch.lower()}-records.csv"):
            c, decision = r["incident"], r["decision"]
            require(c not in seen and assignments[c] == batch and operations[c] == r["operation"],
                    f"{c} unexpected disposition")
            require(decision in {"EDIT", "KEEP", "GAP"} and r["basis"].strip(), f"{c} missing decision")
            require((c in edited) == (decision == "EDIT"), f"{c} change without matching decision")
            require(totals(r) == counts(exported[c]), f"{c} final counts disagree")
            require(before[c] == exported[c], f"{c} unrecorded mapping or missing step")
            seen.add(c)
    require(seen == assignments.keys(), "Missing review decisions")
    missing = {}
    for r in read(HERE / "evidence.csv"):
        c, step = r["step"].split("/")
        actual = rows[c, step]
        require((c, step) not in missing and r["basis"].strip(), f"{c}/{step} invalid evidence review")
        for k in ("sources", "checked", "outcome"):
            require(actual[k] == r[k], f"{c}/{step} evidence mismatch on {k}")
        require(actual["performed_by"] == r["performer"], f"{c}/{step} performer mismatch")
        missing[c, step] = r["checked"]
    original_gaps = {tuple(r["step"].split("/"))
                     for f in (HERE.parent / "step-review").glob("batch-??.csv")
                     for r in read(f) if not r["checked"]}
    require(missing.keys() == original_gaps, "Original evidence gaps mismatch")
    require({k for k, r in rows.items() if not r["checked"]} == {k for k, v in missing.items() if not v},
            "Unchecked steps mismatch")
    fields = set()
    for r in read(HERE / "revisions.csv"):
        key = tuple(r["step"].split("/"))
        field = r["field"]
        require((key, field) not in fields and r["previous"] != r["revised"], f"{key} invalid revision")
        require(rows[key][field] == r["revised"] and r["basis"].strip(), f"{key} revision mismatch")
        fields.add((key, field))
    print(f"{len(seen)} records, {len(batches)} operations, {len(evidence)} steps, {len(pairs)} links")
    print(f"{changes['MAP']} revisions, {changes['NEW']} additions, {changes['DROP']} now unmapped, {changes['JOIN']} joined")


if __name__ == "__main__":
    main()
