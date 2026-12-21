"""Write the built tables as CSV, SQLite and XLSX, plus a summary report."""

from __future__ import annotations

import csv
import sqlite3
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from ..lint import RULES, lint
from ..lint import summary as lint_summary
from ..validate import Dataset
from .tables import all_tables, columns, count_values

# Sheets in the XLSX, in order. Other tables are in CSV and SQLite only.
XLSX_SHEETS = ["incidents", "operations", "incident_models", "incident_harnesses", "quantities", "sources", "leads",
               "organizations", "actors", "harnesses", "models", "incident_steps", "incident_techniques",
               "incident_safeguards", "step_safeguards"]


def write_csv(tables: dict[str, list[dict]], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=columns(name, rows), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def write_sqlite(tables: dict[str, list[dict]], path: Path) -> None:
    path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    for name, rows in tables.items():
        cols = columns(name, rows)
        if not cols:
            continue
        con.execute(f'CREATE TABLE "{name}" ({", ".join(f"{c!r}" for c in cols)})')
        con.executemany(
            f'INSERT INTO "{name}" VALUES ({", ".join("?" for _ in cols)})',
            [[r.get(c) if not isinstance(r.get(c), bool) else int(r[c]) for c in cols] for r in rows],
        )
    con.commit()
    con.close()


def write_xlsx(tables: dict[str, list[dict]], path: Path) -> None:
    wb = Workbook()
    wb.remove(wb.active)
    for name in XLSX_SHEETS:
        rows = tables.get(name, [])
        ws = wb.create_sheet(name[:31])
        cols = columns(name, rows)
        ws.append(cols)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for r in rows:
            ws.append([r.get(c) for c in cols])
        ws.freeze_panes = "B2"
    wb.save(path)


def summary(ds: Dataset, tables: dict[str, list[dict]]) -> str:
    inc, ops = tables["incidents"], tables["operations"]

    def table(title: str, counter: Counter, ops_counter: Counter | None = None) -> list[str]:
        lines = [f"### {title}", "", "| Value | Records |" + (" Operations |" if ops_counter is not None else ""),
                 "|---|---|" + ("---|" if ops_counter is not None else "")]
        for value, n in counter.most_common():
            lines.append(f"| {value or '(none)'} | {n} |" + (f" {ops_counter.get(value, 0)} |" if ops_counter is not None else ""))
        return lines + [""]

    def split(rows, col):
        return count_values(rows, col, keep_empty=True)

    lines = ["# Register summary", "", "Built by `acr build` from data/.", "",
             f"- Records: {len(inc)}", f"- Operations (records with no parent, with everything under them): {len(ops)}",
             f"- Sources: {len(ds.objects['source'])}", f"- Leads: {len(ds.objects['lead'])}",
             f"- Operations with a victim country: {sum(1 for o in ops if o['victim_countries'])}", ""]
    lines += table("Kind", Counter(r["kind"] for r in inc), Counter(o["kind"] for o in ops))
    lines += table("How AI took part", Counter(r["ai_role"] for r in inc), split(ops, "ai_roles"))
    lines += table("Harness family", split(inc, "harness_families"), split(ops, "harness_families"))
    lines += table("Model family (all links)", split(inc, "model_families"), split(ops, "model_families"))
    lines += table("Actor type", Counter(r["actor_type"] for r in inc), split(ops, "actor_types"))
    lines += table("Attacker origin", split(inc, "attacker_origin"), split(ops, "attacker_origin"))
    lines += table("Victim country", split(inc, "victim_countries"), split(ops, "victim_countries"))
    lines += table("Confidentiality (VERIS)", Counter(r["confidentiality"] for r in inc), Counter(o["confidentiality"] for o in ops))
    gaps = {
        "no activity date": sum(1 for r in inc if not (r["activity_start"] or r["activity_end"])),
        "no victim country or region": sum(1 for r in inc if not (r["victim_countries"] or r["victim_regions"])),
        "no harness identified": sum(1 for r in inc if not r["harnesses"] and r["ai_role"] != "none"),
        "no model identified": sum(1 for r in inc if not r["models"]),
        "no attacker origin": sum(1 for r in inc if not r["attacker_origin"]),
    }
    lines += ["### Gaps", "", "| Records with | Count |", "|---|---|"] + [f"| {k} | {v} |" for k, v in gaps.items()] + [""]
    counts = lint_summary(lint(ds))
    lines += ["### Lint warnings", "", "Run `acr lint` for the list.", "", "| Rule | Count | Meaning |", "|---|---|---|"]
    lines += [f"| {rule} | {n} | {RULES[rule].description} |" for rule, n in counts.items()] + [""]
    return "\n".join(lines)


def build(ds: Dataset, out: Path) -> dict[str, list[dict]]:
    tables = all_tables(ds)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(tables, out / "csv")
    write_sqlite(tables, out / "register.sqlite")
    write_xlsx(tables, out / "register.xlsx")
    (out / "summary.md").write_text(summary(ds, tables), encoding="utf-8")
    return tables
