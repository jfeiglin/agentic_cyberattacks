"""The index page: every visual inline (so its tooltips work), with links and a data table. No JavaScript."""

from __future__ import annotations

import html
import re
from pathlib import Path

from .charts import SECTIONS

REPO = "https://github.com/jfeiglin/agentic_cyberattacks"

CSS = """
:root { color-scheme: light; --ink: #191919; --ink2: #666666; --rule: #e6e6e6; --accent: #1b64be; }
* { box-sizing: border-box; }
body { margin: 0; background: #fff; color: var(--ink); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
a { color: var(--accent); }
header, main, footer { max-width: 980px; margin: 0 auto; padding: 0 20px; }
header { padding-top: 40px; }
h1 { font-size: 30px; line-height: 1.2; margin: 0 0 8px; }
.lede { color: var(--ink2); max-width: 720px; margin: 0 0 24px; }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 12px; margin: 0 0 24px; padding: 0; }
.stats div { border: 1px solid var(--rule); border-radius: 8px; padding: 12px 14px; }
.stats dt { color: var(--ink2); font-size: 13px; }
.stats dd { margin: 2px 0 0; font-size: 26px; font-weight: 650; }
nav { display: flex; flex-wrap: wrap; gap: 8px 18px; padding: 12px 0; border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); position: sticky; top: 0; background: #fff; z-index: 2; font-size: 15px; }
nav a { text-decoration: none; }
h2 { font-size: 22px; margin: 48px 0 8px; }
figure { margin: 24px 0 40px; }
figure svg { display: block; width: 100%; height: auto; }
figure svg g[id^="t-"] > * { transition: opacity .1s; }
figure svg g[id^="t-"]:hover > * { opacity: .72; }
figcaption { font-size: 14px; color: var(--ink2); margin-top: 6px; }
figcaption a { margin-right: 14px; }
details { font-size: 13px; margin-top: 6px; }
summary { cursor: pointer; color: var(--accent); }
.table-wrap { max-height: 360px; overflow: auto; border: 1px solid var(--rule); border-radius: 6px; margin-top: 8px; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 4px 10px; border-bottom: 1px solid var(--rule); white-space: nowrap; }
th { position: sticky; top: 0; background: #f7f7f7; }
footer { color: var(--ink2); font-size: 14px; border-top: 1px solid var(--rule); padding: 20px; margin-top: 40px; }
"""

STAT_LABELS = [
    ("records", "Records"), ("operations", "Operations"), ("victim_countries", "Victim countries"),
    ("harness_families", "Harness families"), ("model_families", "Model families"), ("sources", "Sources"),
    ("leads", "Leads screened"),
]


def section_id(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def inline_svg(path: Path, title: str) -> str:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"<\?xml[^>]*\?>\s*", "", text)
    text = re.sub(r"<!DOCTYPE[^>]*>\s*", "", text)
    return text.replace("<svg ", f'<svg role="img" aria-label="{html.escape(title)}" ', 1)


def data_table(rows: list[dict]) -> str:
    if not rows:
        return "<p>No rows.</p>"
    cols: list[str] = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = "".join("<tr>" + "".join(f"<td>{html.escape('' if r.get(c) is None else str(r.get(c)))}</td>" for c in cols)
                   + "</tr>" for r in rows)
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def write_index(out: Path, done: list[dict], stats: dict, as_of: str) -> Path:
    parts = [
        "<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Agentic cyberattack register: charts and maps</title>",
        '<meta name="description" content="Charts and maps of publicly reported cyberattacks in which AI agents took part.">',
        f"<style>{CSS}</style>", "</head>", "<body>", "<header>",
        "<h1>Agentic cyberattack register</h1>",
        '<p class="lede">Charts and maps of publicly reported cyberattacks in which AI took part, drawn from the '
        f"register's data and rebuilt on every change. Data as of {html.escape(as_of)}. "
        f'<a href="{REPO}">Data, method and sources</a>.</p>',
        '<dl class="stats">',
    ]
    for key, lab in STAT_LABELS:
        if key in stats:
            parts.append(f"<div><dt>{lab}</dt><dd>{stats[key]:,}</dd></div>")
    parts += ["</dl>", "<nav>"]
    parts += [f'<a href="#{section_id(s)}">{html.escape(s)}</a>' for s in SECTIONS]
    parts += ["</nav>", "</header>", "<main>"]
    for section in SECTIONS:
        items = [x for x in done if x["chart"].section == section]
        if not items:
            continue
        parts.append(f'<section id="{section_id(section)}"><h2>{html.escape(section)}</h2>')
        for x in items:
            ch = x["chart"]
            slug = ch.slug
            parts.append(f'<figure id="{slug}">')
            parts.append(inline_svg(x["files"]["svg"], ch.title))
            parts.append(f'<figcaption><a href="{slug}.svg">SVG</a><a href="{slug}.png">PNG</a>'
                         f'<a href="{slug}.csv">CSV</a><a href="#{slug}">Link</a></figcaption>')
            parts.append(f"<details><summary>Data table</summary>{data_table(x['table'].rows)}</details>")
            parts.append("</figure>")
        parts.append("</section>")
    parts += [
        "</main>",
        "<footer>",
        f'Data: CC BY 4.0, <a href="{REPO}">agentic_cyberattacks</a>. Counting rules: operations are the default '
        "unit; records without confirmed AI use are left out of AI-use visuals; harness, model, origin and outcome "
        f'visuals leave out unsanctioned agents. See <a href="{REPO}/blob/main/METHODOLOGY.md">METHODOLOGY</a>. '
        'The basemap comes from Natural Earth (public domain). Technique names come from '
        '<a href="https://attack.mitre.org/resources/legal-and-branding/terms-of-use/">MITRE ATT&amp;CK</a> and '
        '<a href="https://github.com/mitre-atlas/atlas-data">MITRE ATLAS</a> '
        '(© 2021–2026 MITRE, <a href="https://www.apache.org/licenses/LICENSE-2.0">Apache License 2.0</a>).',
        "</footer>", "</body>", "</html>", "",
    ]
    path = out / "index.html"
    path.write_text("\n".join(parts), encoding="utf-8")
    return path
