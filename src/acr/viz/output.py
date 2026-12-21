"""Render every registered visual (SVG, PNG and CSV) and the index page."""

from __future__ import annotations

import csv
import os
import subprocess
from pathlib import Path

from ..paths import ROOT
from . import tables as T
from .charts import CHARTS, Chart
from .render import save
from .site import write_index

REPO_URL = "github.com/jfeiglin/agentic_cyberattacks"


def git_stamp(root: Path = ROOT) -> tuple[str, str]:
    """(short commit, commit date) of HEAD; the visuals quote these instead of the clock."""
    def git(*args: str) -> str:
        try:
            return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                                  check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return ""
    sha = (os.environ.get("GITHUB_SHA") or git("rev-parse", "HEAD"))[:7]
    return sha or "unknown", git("log", "-1", "--format=%cs")


def write_csv(rows: list[dict], path: Path) -> None:
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def render_all(tables: dict[str, list[dict]], out: Path, only: list[str] | None = None,
               stamp: tuple[str, str] | None = None) -> list[dict]:
    sha, date = stamp or git_stamp()
    as_of = f"{date} ({sha})" if date else sha
    footer = f"Agentic cyberattack register \u00b7 data as of {as_of} \u00b7 CC BY 4.0 \u00b7 {REPO_URL}"
    d = T.Data(tables)
    out.mkdir(parents=True, exist_ok=True)
    charts: list[Chart] = [c for c in CHARTS if not only or c.slug in only]
    unknown = set(only or []) - {c.slug for c in CHARTS}
    if unknown:
        raise SystemExit(f"unknown visual(s): {', '.join(sorted(unknown))}")
    done = []
    for ch in charts:
        t = ch.table(d)
        write_csv(t.rows, out / f"{ch.slug}.csv")
        page = ch.draw(ch, t, footer)
        files = save(page, out)
        page.fig.clear()
        done.append({"chart": ch, "table": t, "files": files, "subtitle": ch.subtitle.format(**t.meta)})
    if not only:
        write_index(out, done, T.headline(d), as_of)
    return done
