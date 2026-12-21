"""Compare the outcome charts to the SQLite export and two reviewed cases."""

import csv
import sqlite3
from pathlib import Path

BUILD = Path(__file__).resolve().parents[2] / "build"
OUTCOMES = ("succeeded", "partially_succeeded", "failed", "blocked", "mixed")


def check(ok, where):
    if not ok:
        raise ValueError(where)


def rows(slug, field):
    with (BUILD / "visuals" / f"{slug}.csv").open(encoding="utf-8-sig", newline="") as f:
        result = {}
        for row in csv.DictReader(f):
            key = row[field]
            check(key not in result, f"{slug} duplicate {key}")
            result[key] = row
        return result


def regression_cases(db):
    # These checks use the reviewed revision. Reassess them if new evidence changes a case.
    outcomes = db.execute("""
        SELECT step_id, result, performed_by FROM eligible
        WHERE incident = 'C158' AND step_id IN ('step-012','step-025') ORDER BY step_id
    """).fetchall()
    check(outcomes == [("step-012", "failed", "unknown"), ("step-025", "succeeded", "unknown")],
          "C158 separate attempts and unresolved attribution")
    for parent, child, step, performer in (
        ("step-002", "C191", "step-002", "ai"), ("step-012", "C192", "step-004", "human")
    ):
        link = db.execute("SELECT same_as FROM incident_steps WHERE incident='C190' AND step_id=?",
                          (parent,)).fetchone()
        check(link == (f"{child}/{step}",), f"C190/{parent} direct occurrence")
        # The unrestricted export keeps both workflows. The attacker AI view
        # excludes C192's manual child, even when its parent mentions the same action.
        canonical = db.execute("""
            SELECT incident, performed_by FROM incident_steps
            WHERE same_as IS NULL AND checked IS NOT NULL
              AND ((incident = 'C190' AND step_id = ?) OR (incident = ? AND step_id = ?))
        """, (parent, child, step)).fetchall()
        check(canonical == [(child, performer)], f"C190/{parent} distinct performer and count")
        counted = db.execute("""
            SELECT incident, performed_by FROM eligible
            WHERE (incident = 'C190' AND step_id = ?) OR (incident = ? AND step_id = ?)
        """, (parent, child, step)).fetchall()
        check(counted == (canonical if child == "C191" else []), f"C190/{parent} scope")


def main():
    db = sqlite3.connect((BUILD / "register.sqlite").as_uri() + "?mode=ro", uri=True)
    db.execute("""
        CREATE TEMP VIEW eligible AS
        SELECT s.incident, s.step_id, i.operation, s.aggregate, s.performed_by, s.outcome AS result,
               COALESCE(s.tactic,'unspecified') AS tactic, COALESCE(s.intervention,'unknown') AS intervention
        FROM incident_steps s JOIN incidents i ON i.id = s.incident
        WHERE s.checked IS NOT NULL AND s.same_as IS NULL
          AND i.ai_role NOT IN ('unsanctioned_agent','unconfirmed','none')
    """)
    regression_cases(db)
    blocks = rows("step-interventions", "intervention")
    seen_blocks = set()
    for group, slug, unit in [(0, "step-outcomes", "individual"), (1, "aggregate-outcomes", "aggregate")]:
        chart = rows(slug, "tactic")
        expected = db.execute("""
            SELECT tactic, COUNT(*), COUNT(DISTINCT operation)
            FROM eligible WHERE aggregate=? GROUP BY tactic
        """, (group,)).fetchall()
        check(set(chart) == {r[0] for r in expected}, f"{slug} tactics")
        for tactic, total, ops in expected:
            counts = dict(db.execute("""
                SELECT result, COUNT(*) FROM eligible WHERE aggregate=? AND tactic=? GROUP BY result
            """, (group, tactic)))
            known = total - counts.get("unknown", 0)
            row = chart[tactic]
            for key, n in (("total", total), ("operations", ops), ("known", known)):
                check(int(row[key]) == n, f"{slug} {tactic} {key}")
            for outcome in (*OUTCOMES, "unknown"):
                count = counts.get(outcome, 0)
                check(int(row[outcome]) == count, f"{slug} {tactic} {outcome}")
                if outcome != "unknown":
                    pct = row[outcome + "_pct"]
                    check(float(pct) == round(100 * count / known, 2) if known else not pct,
                          f"{slug} {tactic} {outcome} denominator")
        per_type = {kind: (n, ops) for kind, n, ops in db.execute("""
            SELECT intervention, COUNT(*), COUNT(DISTINCT operation) FROM eligible
            WHERE aggregate=? AND result='blocked' GROUP BY intervention
        """, (group,))}
        seen_blocks.update(per_type)
        for kind, row in blocks.items():
            actual = int(row[unit + "s"]), int(row[unit + "_operations"])
            check(actual == per_type.get(kind, (0, 0)), f"{unit} {kind}")
        print(slug, len(chart), "tactics,", sum(r[1] for r in expected), "observations")
    check(seen_blocks == blocks.keys(), "Missing or extraneous intervention categories")
    print(len(blocks), "intervention categories. C158 and C190 checked.")
    db.close()


if __name__ == "__main__":
    main()
