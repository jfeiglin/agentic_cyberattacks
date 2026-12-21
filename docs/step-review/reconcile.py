"""Reconcile this review's ledgers with a CSV build of the same revision."""

import csv
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPORT = HERE.parents[1] / "build" / "csv"


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def step_id(row):
    return f"{row['incident']}/{row['step_id']}"


def main():
    register = {}
    batches = {}
    for row in rows(HERE / "register.csv"):
        incident = row["incident"]
        batch = row["batch"]
        root = row["operation"]
        require(incident not in register, f"Repeated record {incident}")
        require(batches.setdefault(root, batch) == batch, f"Split operation {root}")
        register[incident] = (root, int(row["original_steps"]))
    operations = {r["id"]: r["operation"] for r in rows(EXPORT / "incidents.csv")}
    require(operations == {k: v[0] for k, v in register.items()}, "Record or operation mismatch")

    originals = {}
    counts = Counter()
    migrated = {}
    for file in sorted((HERE.parent / "migrations" / "steps-v2").glob("*.csv")):
        for row in rows(file):
            incident = row["incident"]
            root = row["operation"]
            require(migrated.setdefault(incident, root) == root, f"Conflicting root for {incident}")
            if not row["step_id"]:
                continue
            key = step_id(row)
            require(key not in originals, f"Repeated original {key}")
            originals[key] = row["operation"]
            counts[row["incident"]] += 1
    require(migrated == operations, "Migration records differ from the build")
    require(counts == Counter({k: v[1] for k, v in register.items()}), "Original counts differ")

    steps = {}
    for row in rows(EXPORT / "incident_steps.csv"):
        key = step_id(row)
        require(key not in steps, f"Repeated step {key}")
        steps[key] = row
    for key, row in steps.items():
        if target := row["same_as"]:
            other = steps[target]
            require(not other["same_as"], f"Chained repeat at {key}")
            require(row["incident"] != other["incident"] and
                    operations[row["incident"]] == operations[other["incident"]],
                    f"Invalid repeat at {key}")
            # Exact repeats may have different pinned techniques and therefore different tactics.
            if row["techniques"] == other["techniques"]:
                require(row["tactic"] == other["tactic"], f"Inconsistent tactic for {key}")
            for field in ("performed_by", "outcome", "aggregate", "intervention", "checked"):
                require(row[field] == other[field], f"{key} differs from {target} on {field}")

    mappings = set()
    for row in rows(EXPORT / "incident_techniques.csv"):
        pair = step_id(row), row["technique"]
        require(pair not in mappings, f"Repeated mapping {pair}")
        mappings.add(pair)
    reviewed = set()
    seen = set()
    current = set()
    classified = set()
    print("batch  originals  split  joined  steps  unchecked  repeats")
    for batch in sorted(set(batches.values())):
        observed, parts, actions = set(), set(), set()
        for row in rows(HERE / f"batch-{batch}.csv"):
            original = row["original_step"]
            part = row["review_step"]
            key = row["step"]
            root = row["operation"]
            require(originals[original] == root and batches[root] == batch, f"Wrong batch for {original}")
            require(part not in seen, f"Duplicate review ID {part}")
            incident = original.split("/")[0]
            require(key.startswith(incident + "/") and part.startswith(incident + "/"),
                    f"Review changed record for {original}")
            require(part == original or part not in originals, f"Reused original ID {part}")
            require(row["basis"].strip(), f"Missing decision for {part}")
            step = steps[key]
            expected = {
                "performer": step["performed_by"],
                "canonical_step": step["same_as"],
                "sources": step["sources"].replace("; ", " "),
                "aggregate": "1" if step["aggregate"] == "True" else "0",
            }
            for name in ("performer_status", "outcome", "outcome_status", "tactic",
                         "intervention", "checked"):
                expected[name] = step[name]
            for name, value in expected.items():
                require(row[name] == value, f"{part} differs from {key} on {name}")
            seen.add(part)
            observed.add(original)
            parts.add(part)
            actions.add(key)
            classified.add((key, row["technique"]))

        require(observed <= parts and actions <= parts, f"Missing review IDs in batch {batch}")
        require(all(k not in steps for k in parts - actions), f"Retired ID active in batch {batch}")
        reviewed.update(observed)
        current.update(actions)
        unchecked = sum(not steps[k]["checked"] for k in actions)
        repeats = sum(bool(steps[k]["same_as"]) for k in actions)
        print(f"{batch:>5} {len(observed):>10} {len(parts - observed):>6} {len(parts - actions):>7}"
              f" {len(actions):>6} {unchecked:>10} {repeats:>8}")

    require(reviewed == originals.keys(), "Incomplete original coverage")
    require(current == steps.keys(), "Steps differ from the build")
    require(classified == mappings, "Technique links differ from the build")
    print(f"{len(reviewed)} originals, {len(steps)} steps and {len(mappings)} mappings reconciled.")


if __name__ == "__main__":
    main()
