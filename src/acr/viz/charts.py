"""The registry of visuals: what each shows, which table feeds it, and how it is drawn."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import partial
from typing import Callable

from . import tables as T
from .maps import BINS, bin_label, choropleth, map_aspect
from .render import (BLUE_ORDINAL, EMPTY, GRID, INK, INK2, MARGIN, MUTED, ORANGE_ORDINAL, SLOTS, WIDTH, Page,
                     end_labels, heatmap, hbars, month_ticks, rounded_bar, text_width, vbars)

INNER = WIDTH - 2 * MARGIN
ROW = 0.3  # inches per horizontal bar
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
NOT_AI = "Records without confirmed AI use (role unconfirmed or none) are left out: {records_left_out} records."
NOT_ATTACKER = ("Records without confirmed AI use and unsanctioned-agent cases are left out: {records_left_out} "
                "records, so this covers {ops_n} operations.")
MULTI = "An operation can count under more than one value, so the counts don't add up to a total."


@dataclass
class Chart:
    slug: str
    section: str
    title: str
    table: Callable[[T.Data], T.Table]
    draw: Callable[["Chart", T.Table, str], Page]
    subtitle: str = ""
    notes: list[str] = field(default_factory=list)

    def page(self, t: T.Table, footer: str, body: float, legend=None, extra_notes=()) -> Page:
        meta = {**t.meta}
        return Page(self.slug, self.title, self.subtitle.format(**meta), footer, body,
                    notes=[n.format(**meta) for n in [*self.notes, *extra_notes]], legend=legend or [])


def fmt_month(m: str) -> str:
    y, mo = m.split("-")
    return f"{MONTHS[int(mo) - 1]} {y}"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def label_width(labels: list[str], size: float = 9) -> float:
    return max([text_width(s, size) for s in labels] + [0.5]) + 0.15


# --- Generic forms --------------------------------------------------------------------------------

def bar_chart(ch: Chart, t: T.Table, footer: str, *, label_key: str, value_key: str, unit: str,
              muted=lambda r: False, colour: str = SLOTS[0]) -> Page:
    rows = t.rows
    page = ch.page(t, footer, max(len(rows), 1) * ROW + 0.1)
    if not rows:
        page.empty()
        return page
    labels = [r[label_key] for r in rows]
    lw = label_width(labels)
    ax = page.axes(MARGIN + lw, 0.05, INNER - lw, len(rows) * ROW)
    stacks = [[(r[value_key], MUTED if muted(r) else colour, f"{r[label_key]}: {plural(r[value_key], unit)}")]
              for r in rows]
    hbars(page, ax, labels, stacks, totals=[str(r[value_key]) for r in rows],
          label_colors=[INK2 if muted(r) else INK for r in rows])
    return page


def stacked_bar_chart(ch: Chart, t: T.Table, footer: str, *, key: str, label_key: str, part_key: str,
                      parts: list[tuple[str, str, str]], value_key: str, unit: str, max_rows: int | None = None,
                      muted_label=lambda k: False) -> Page:
    """parts: (part id, legend label, colour). One bar per distinct key, in row order."""
    keys, labels = [], {}
    for r in t.rows:
        if r[key] not in labels:
            keys.append(r[key])
            labels[r[key]] = r[label_key]
    shown = keys[:max_rows] if max_rows else keys
    extra = [f"{len(keys) - len(shown)} more not shown; all are in the CSV."] if len(shown) < len(keys) else []
    present = {r[part_key] for r in t.rows if r[value_key]}
    legend = [(lab, colour) for pid, lab, colour in parts if pid in present]
    page = ch.page(t, footer, max(len(shown), 1) * ROW + 0.1, legend=legend, extra_notes=extra)
    if not shown:
        page.empty()
        return page
    vals = {(r[key], r[part_key]): r[value_key] for r in t.rows}
    lw = label_width([labels[k] for k in shown])
    ax = page.axes(MARGIN + lw, 0.05, INNER - lw, len(shown) * ROW)
    stacks, totals = [], []
    for k in shown:
        segs = []
        for pid, lab, colour in parts:
            v = vals.get((k, pid), 0)
            segs.append((v, colour, f"{labels[k]}, {lab.lower()}: {plural(v, unit)}"))
        stacks.append(segs)
        totals.append(str(sum(v for v, _, _ in segs)))
    hbars(page, ax, [labels[k] for k in shown], stacks, totals=totals,
          label_colors=[INK2 if muted_label(k) else INK for k in shown])
    return page


def heatmap_chart(ch: Chart, t: T.Table, footer: str, *, row_key: str, row_label: str, col_key: str,
                  col_label: str, value_key: str, unit: str, rotation: float = 35,
                  muted_cols: tuple[str, ...] = ()) -> Page:
    rows, cols, rl, cl = [], [], {}, {}
    for r in t.rows:
        if r[row_key] not in rl:
            rows.append(r[row_key])
            rl[r[row_key]] = r[row_label]
        if r[col_key] not in cl:
            cols.append(r[col_key])
            cl[r[col_key]] = r[col_label]
    col_space = (max([text_width(cl[c], 8) for c in cols] + [0.3]) * (0.58 if rotation else 0) + 0.3)
    cell_h = 0.34
    page = ch.page(t, footer, max(len(rows), 1) * cell_h + col_space + 0.1)
    if not rows:
        page.empty()
        return page
    vals = {(r[row_key], r[col_key]): r[value_key] for r in t.rows}
    lw = label_width([rl[k] for k in rows], 8.5)
    width = min(INNER - lw - (0.9 if rotation else 0), len(cols) * 0.62)
    ax = page.axes(MARGIN + lw, 0.05, width, len(rows) * cell_h)
    values = [[vals.get((a, b), 0) for b in cols] for a in rows]
    tips = [[f"{rl[a]} \u2192 {cl[b]}: {plural(vals.get((a, b), 0), unit)}" for b in cols] for a in rows]
    heatmap(page, ax, [rl[k] for k in rows], [cl[c] for c in cols], values, tips, col_rotation=rotation,
            muted_cols=tuple(j for j, c in enumerate(cols) if c in muted_cols))
    return page


def small_multiples(ch: Chart, t: T.Table, footer: str, *, cols: int, unit: str) -> Page:
    fams, names, totals = [], {}, {}
    for r in t.rows:
        if r["family"] not in names:
            fams.append(r["family"])
            names[r["family"]] = r["name"]
            totals[r["family"]] = r["total"]
    months = sorted({r["month"] for r in t.rows})
    grid_rows = max(1, -(-len(fams) // cols))
    cell_w, cell_h, title_h, tick_h, gap = INNER / cols, 1.15, 0.28, 0.42, 0.12
    body = grid_rows * (title_h + cell_h + tick_h) + 0.1
    page = ch.page(t, footer, body)
    if not fams:
        page.empty()
        return page
    vals = {(r["family"], r["month"]): r["operations"] for r in t.rows}
    for i, fam in enumerate(fams):
        ymax = max([vals.get((fam, m), 0) for m in months] + [1])
        gr, gc = divmod(i, cols)
        left = MARGIN + gc * cell_w
        bottom = body - (gr + 1) * (title_h + cell_h + tick_h) + tick_h
        ax = page.axes(left + gap / 2, bottom, cell_w - gap, cell_h)
        series = [[(vals.get((fam, m), 0), SLOTS[0], f"{names[fam]}, {fmt_month(m)}: "
                    f"{plural(vals.get((fam, m), 0), unit)} first disclosed")] for m in months]
        vbars(page, ax, months, series, ymax=ymax, bar=0.8, grid=False, tick_every=6 if len(months) > 12 else 3)
        w_ax = cell_w - gap
        total = f"{totals[fam]} total"
        title = names[fam]
        room = w_ax - text_width(total, 8) - 0.12
        while text_width(title, 9, True) > room and len(title) > 4:
            title = title[:-2].rstrip(" ,") + "\u2026"
        ax.text(0, 1.06, title, transform=ax.transAxes, size=9, weight="bold", color=INK, va="bottom")
        ax.text((text_width(title, 9, True) + 0.08) / w_ax, 1.06, total,
                transform=ax.transAxes, size=8, color=INK2, va="bottom")
    return page


# --- Specific visuals -----------------------------------------------------------------------------

def draw_operations_by_month(ch: Chart, t: T.Table, footer: str) -> Page:
    months = sorted({r["month"] for r in t.rows})
    panel_h, title_h, tick_h = 1.7, 0.3, 0.45
    body = 2 * (panel_h + title_h + tick_h) + 0.05
    page = ch.page(t, footer, body)
    if not months:
        page.empty()
        return page
    vals = {(r["basis"], r["month"]): r["operations"] for r in t.rows}
    ymax = max(vals.values()) or 1
    yl = 0.4
    for k, (basis, heading, verb) in enumerate([
        ("disclosed", f"By month first disclosed ({t.meta['disclosed_n']} of {t.meta['ops_n']} operations)", "first disclosed"),
        ("activity_start", f"By month activity started ({t.meta['activity_n']} of {t.meta['ops_n']} operations)", "started"),
    ]):
        bottom = body - (k + 1) * (panel_h + title_h + tick_h) + tick_h
        ax = page.axes(MARGIN + yl, bottom, INNER - yl, panel_h)
        series = [[(vals.get((basis, m), 0), SLOTS[0], f"{fmt_month(m)}: {plural(vals.get((basis, m), 0), 'operation')} {verb}")]
                  for m in months]
        vbars(page, ax, months, series, ymax=ymax)
        page.fig.text(MARGIN / WIDTH, (page.footer_h + bottom + panel_h + 0.12) / page.height, heading,
                      size=9.5, weight="bold", color=INK)
    return page


def draw_cumulative(ch: Chart, t: T.Table, footer: str) -> Page:
    months = sorted({r["month"] for r in t.rows})
    groups = [g for g, _ in T.ROLE_GROUPS]
    totals = t.meta.get("totals", {})
    labels = {g: f"{g} \u00b7 {totals.get(g, 0)}" for g in groups}
    lab_w = max(text_width(s, 8.5) for s in labels.values()) + 0.25
    page = ch.page(t, footer, 3.6)
    if not months:
        page.empty()
        return page
    yl = 0.4
    ax = page.axes(MARGIN + yl, 0.5, INNER - yl - lab_w, 3.0)
    vals = {(r["group"], r["month"]): r["operations"] for r in t.rows}
    ymax = max(vals.values()) or 1
    ax.set_xlim(-0.3, len(months) - 0.7)
    ax.set_ylim(0, ymax * 1.08)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=7.5, labelcolor=INK2)
    ax.axhline(0, color=INK2, linewidth=0.6)
    month_ticks(ax, months)
    ends = []
    for k, g in enumerate(groups):
        ys = [vals.get((g, m), 0) for m in months]
        ax.plot(range(len(months)), ys, color=SLOTS[k], linewidth=2, solid_capstyle="round", zorder=2)
        for i, (m, y) in enumerate(zip(months, ys)):
            ax.plot([i], [y], marker="o", markersize=4, color=SLOTS[k], markeredgecolor="white",
                    markeredgewidth=0.8, zorder=3)
            # A larger, invisible target carries the tooltip, so the pointer needn't land on the dot.
            (hit,) = ax.plot([i], [y], marker="o", markersize=11, color=SLOTS[k], alpha=0, zorder=4)
            page.tip(hit, f"{g}, to end of {fmt_month(m)}: {plural(y, 'operation')}")
        ends.append((ys[-1], labels[g], SLOTS[k]))
    end_labels(ax, ends, len(months) - 0.55, min_gap=ymax * 0.07)
    return page


def draw_map(ch: Chart, t: T.Table, footer: str, *, counts: dict[str, int], ramp: list[str], unit: str) -> Page:
    aspect = map_aspect()
    legend = [(bin_label(lo, hi), ramp[i]) for i, (lo, hi) in enumerate(BINS)] + [("None recorded", EMPTY)]
    page = ch.page(t, footer, INNER * aspect + 0.05, legend=legend)
    ax = page.axes(MARGIN, 0.02, INNER, INNER * aspect)
    names = {k: T.country_name(k) for k in counts}
    choropleth(page, ax, counts, ramp, unit, names)
    return page


def draw_victim_map(ch: Chart, t: T.Table, footer: str) -> Page:
    return draw_map(ch, t, footer, counts={r["iso3"]: r["operations"] for r in t.rows}, ramp=BLUE_ORDINAL,
                    unit="operations")


def draw_origin_map(ch: Chart, t: T.Table, footer: str) -> Page:
    counts: dict[str, int] = {}
    for r in t.rows:
        counts[r["iso3"]] = r["total"]
    return draw_map(ch, t, footer, counts=counts, ramp=ORANGE_ORDINAL, unit="operations")


def draw_victim_countries(ch: Chart, t: T.Table, footer: str) -> Page:
    top = T.Table(t.rows[:25], t.meta)
    extra = max(0, len(t.rows) - 25)
    ch2 = Chart(ch.slug, ch.section, ch.title, ch.table, ch.draw, ch.subtitle,
                ch.notes + ([f"{extra} more countries are in the CSV and on the map."] if extra else []))
    return bar_chart(ch2, top, footer, label_key="country", value_key="operations", unit="operation")


def draw_attacker_origin(ch: Chart, t: T.Table, footer: str) -> Page:
    parts = [(g, g, SLOTS[i]) for i, (g, _) in enumerate(T.CUE_GROUPS)] + [(T.NO_CUE, T.NO_CUE, MUTED)]
    return stacked_bar_chart(ch, t, footer, key="iso3", label_key="country", part_key="cue", parts=parts,
                             value_key="operations", unit="operation", max_rows=20)


def draw_ai_role(ch: Chart, t: T.Table, footer: str) -> Page:
    rows = t.rows
    page = ch.page(t, footer, len(rows) * ROW + 0.45)
    if not rows:
        page.empty()
        return page
    labels = [r["label"] for r in rows]
    lw = label_width(labels)
    gap = 0.35
    pw = (INNER - lw - gap) / 2
    colours = [MUTED if r["excluded"] else SLOTS[0] for r in rows]
    for k, unit in enumerate(["records", "operations"]):
        ax = page.axes(MARGIN + lw + k * (pw + gap), 0.05, pw, len(rows) * ROW)
        stacks = [[(r[unit], colours[i], f"{r['label']}: {plural(r[unit], unit[:-1])}")] for i, r in enumerate(rows)]
        hbars(page, ax, labels if k == 0 else [""] * len(rows), stacks, totals=[str(r[unit]) for r in rows],
              label_colors=[INK2 if r["excluded"] else INK for r in rows])
        if k == 1:
            ax.set_yticks([])
        ax.text(0, -0.75, unit.capitalize(), size=9, weight="bold", color=INK, va="bottom")
        first_excluded = next((i for i, r in enumerate(rows) if r["excluded"]), None)
        if first_excluded:
            ax.axhline(first_excluded - 0.5, color=GRID, linewidth=0.8, xmin=0, xmax=1)
    return page


def draw_families(ch: Chart, t: T.Table, footer: str) -> Page:
    parts = [("reported", "Reported by a source", SLOTS[0]), ("inferred", "Inferred by the register", SLOTS[1])]
    return stacked_bar_chart(ch, t, footer, key="family", label_key="name", part_key="status", parts=parts,
                             value_key="operations", unit="operation", muted_label=lambda k: k == T.OTHER)


def draw_harness_by_model(ch: Chart, t: T.Table, footer: str) -> Page:
    return heatmap_chart(ch, t, footer, row_key="harness", row_label="harness_name", col_key="model",
                         col_label="model_name", value_key="operations", unit="operation")


def draw_origin_to_victim(ch: Chart, t: T.Table, footer: str) -> Page:
    return heatmap_chart(ch, t, footer, row_key="origin", row_label="origin_name", col_key="victim",
                         col_label="victim_name", value_key="operations", unit="operation")


def draw_harness_trends(ch: Chart, t: T.Table, footer: str) -> Page:
    return small_multiples(ch, t, footer, cols=4, unit="operation")


def draw_model_trends(ch: Chart, t: T.Table, footer: str) -> Page:
    return small_multiples(ch, t, footer, cols=3, unit="operation")


def draw_sector_trends(ch: Chart, t: T.Table, footer: str) -> Page:
    return small_multiples(ch, t, footer, cols=2, unit="operation")


def draw_sector_by_country(ch: Chart, t: T.Table, footer: str) -> Page:
    return heatmap_chart(ch, t, footer, row_key="sector", row_label="sector_name", col_key="country",
                         col_label="country_name", value_key="operations", unit="operation")


def draw_sector_by_harness(ch: Chart, t: T.Table, footer: str) -> Page:
    return heatmap_chart(ch, t, footer, row_key="sector", row_label="sector_name", col_key="harness",
                         col_label="harness_name", value_key="operations", unit="operation")


def draw_safeguards(ch: Chart, t: T.Table, footer: str) -> Page:
    """Record counts by evidence, with a separate column for deduplicated operations."""
    groups = {}
    for r in t.rows:
        groups.setdefault(r["finding"], []).append(r)
    m = t.meta
    labels = [rows[0]["label"] for rows in groups.values()]
    lw = label_width(labels)
    parts = m["parts"] if any(f != T.NO_MODEL for f, _ in m["parts"]) else []
    n = len(labels)
    bars_h = max(n, 1) * 0.36
    cells_h = n * 0.32
    grid_h = cells_h + 0.65 if parts else 0
    statuses = [("reported", "Reported", SLOTS[0]), ("inferred", "Inferred", SLOTS[1])]
    if any(r["unspecified"] for r in t.rows):
        statuses.append(("unspecified", "Unspecified", MUTED))
    context = [f"Findings limited to attempts are excluded ({plural(m['attempted_n'], 'record')} "
               f"across {plural(m['attempted_ops'], 'operation')})."]
    if m["category"] == "safeguard":
        context.append(f"Evidence shows no bypass was needed in {plural(m['none_needed_n'], 'record')} "
                       f"across {plural(m['none_needed_ops'], 'operation')}.")
    if parts:
        context.append("Several includes alternative models. Links based only on tool prevalence are excluded.")
    page = ch.page(t, footer, bars_h + grid_h + 0.30, extra_notes=context)
    if not groups:
        page.empty("No established findings in this category")
        return page

    # Colour keys in the column headings also identify the corresponding bar segments.
    columns = [*statuses, ("total_operations", "Operations", None)]
    widths = [text_width(heading, 8, True) + (0.32 if colour else 0.16) for _, heading, colour in columns]
    bar_w = INNER - lw - sum(widths) - 0.06
    ax = page.axes(MARGIN + lw, grid_h + 0.03, bar_w, bars_h)
    stacks, totals = [], []
    for rows in groups.values():
        segments = []
        for key, heading, colour in statuses:
            count = sum(r[key] for r in rows)
            segments.append((count, colour, f"{rows[0]['label']} · {heading} · {plural(count, 'record')}"))
        stacks.append(segments)
        totals.append(str(rows[0]["total"]))
    hbars(page, ax, labels, stacks, totals=totals, bar=0.55)
    coords = ax.get_yaxis_transform()
    ax.text(0, -0.68, "Records", size=8, weight="bold", color=INK, transform=coords)
    left = bar_w + 0.06
    for (key, heading, colour), width in zip(columns, widths):
        x = (left + width / 2) / bar_w
        if colour:
            ax.plot([(left + 0.12) / bar_w], [-0.78], marker="s", color=colour, markersize=6,
                    transform=coords, clip_on=False)
        ax.text(x + (0.08 / bar_w if colour else 0), -0.68, heading, size=8, weight="bold", color=INK,
                ha="center", transform=coords)
        for i, rows in enumerate(groups.values()):
            count = sum(r[key] for r in rows) if colour else rows[0][key]
            mark = ax.text(x, i, str(count), size=9, color=INK, ha="center", va="center", transform=coords)
            page.tip(mark, f"{labels[i]} · {heading} · {count}")
        left += width

    if parts:
        page.fig.text(MARGIN / WIDTH, (page.footer_h + cells_h + 0.29) / page.height,
                      "Records by linked model family", size=9, weight="bold", color=INK)
        matrix = page.axes(MARGIN + lw, 0.03, min(INNER - lw, len(parts) * 0.86), cells_h)
        values = [[r["records"] for r in rows] for rows in groups.values()]
        tips = [[f"{r['label']} · {r['family_name']} · {plural(r['records'], 'record')}"
                 for r in rows] for rows in groups.values()]
        muted = tuple(i for i, (f, _) in enumerate(parts) if f in (T.NO_MODEL, T.SEVERAL, T.OTHER))
        heatmap(page, matrix, labels, [name for _, name in parts], values, tips, col_rotation=0, muted_cols=muted)
    return page


PERFORMER_PARTS = [("ai", "AI", SLOTS[0]), ("both", "AI and human", SLOTS[1]), ("human", "Human", SLOTS[2])]


def draw_ai_phases(ch: Chart, t: T.Table, footer: str) -> Page:
    return stacked_bar_chart(ch, t, footer, key="phase", label_key="label", part_key="performed_by",
                             parts=PERFORMER_PARTS, value_key="records", unit="record")


def draw_techniques(ch: Chart, t: T.Table, footer: str) -> Page:
    def short(r):
        name = r["name"] or ""
        s = f"{r['technique']}  {name}".strip()
        if len(s) > 52 and ": " in name:
            # Keep the distinguishing sub-technique visible. CSV retains the parent.
            s = f"{r['technique']}  {name.split(': ', 1)[1]}"
        return s if len(s) <= 52 else s[:51] + "\u2026"
    rows = [{**r, "display": short(r)} for r in t.rows]
    parts = PERFORMER_PARTS + [("unknown", "Unknown or varies", MUTED)]
    return stacked_bar_chart(ch, T.Table(rows, t.meta), footer, key="technique", label_key="display",
                             part_key="performed_by", parts=parts, value_key="records", unit="record")


# A display threshold only. The data tables preserve the exact denominator for every tactic.
MIN_KNOWN = 10
REPORTING_NOTE = ("Victims may disclose mainly successful actions. Vendors and honeypots can observe more failed and "
                  "blocked attempts. These reports cannot establish the odds of success in other attacks.")
SAMPLE_NOTE = ("The sample excludes unchecked actions, duplicates, unsanctioned agents and records without confirmed AI use.")
BLOCK_NOTE = "Blocked means a documented intervention prevented completion. Other unsuccessful attempts count as failed."


def draw_tactic_outcomes(ch: Chart, t: T.Table, footer: str, *, grouped: bool = False) -> Page:
    """Align outcome counts and within-tactic shares, keeping unknowns outside the denominator."""
    parts = [("succeeded", "Succeeded", SLOTS[0]),
             ("mixed", "Mixed", SLOTS[3]) if grouped else ("partially_succeeded", "Partial", SLOTS[2]),
             ("failed", "Failed", SLOTS[1]), ("blocked", "Blocked", SLOTS[6])]
    groups = [
        ("MITRE ATT&CK", [r for r in t.rows if r["tactic"].startswith("TA")]),
        ("MITRE ATLAS", [r for r in t.rows if r["tactic"].startswith("AML.")]),
        ("Other", [r for r in t.rows if r["tactic"] == "unspecified"]),
    ]
    row_h, head = 0.32, 0.38
    body = sum(head + len(rows) * row_h for _, rows in groups if rows)
    page = ch.page(t, footer, max(0.5, body))
    if not t.rows:
        page.empty("No reviewed observations in this group")
        return page

    ax = page.axes(MARGIN, 0, INNER, body)
    ax.set(xlim=(0, INNER), ylim=(body, 0))
    ax.set_axis_off()
    # Use inches for both axes so the space for each label stays fixed across sample sizes.
    left, cell = 1.58, 1.02
    known_x, unknown_x = INNER - 1.12, INNER - 0.32
    unit = "group" if grouped else "action"
    y = 0
    for title, rows in groups:
        if not rows:
            continue
        y += head
        ax.text(0, y - 0.15, title, weight="bold", size=9, va="center")
        for j, (_, label, colour) in enumerate(parts):
            x = left + j * cell
            ax.text(x + cell / 2, y - 0.15, label, ha="center", va="center", size=8.5, weight="bold")
            ax.hlines(y - 0.02, x + 0.07, x + cell - 0.07, color=colour, linewidth=1.8)
        for x, label in ((known_x, "Known / all"), (unknown_x, "Unknown")):
            ax.text(x, y - 0.15, label, ha="center", va="center", size=8, weight="bold", color=INK2)
        ax.vlines(left + len(parts) * cell + 0.025, y, y + len(rows) * row_h, color=GRID, linewidth=0.8)
        for r in rows:
            mid = y + row_h / 2
            name = f"{r['label']} ({r['tactic']})"
            op_tip = f"{name} across {plural(r['operations'], 'operation')}"
            page.tip(ax.text(0, mid, r["label"], va="center", size=8.8), op_tip)
            known, total = r["known"], r["total"]
            for j, (key, label, colour) in enumerate(parts):
                x0, x1 = left + j * cell + 0.10, left + (j + 1) * cell - 0.10
                n = r[key]
                tip = f"{name} · {label} · {n:,} of {known:,} known"
                pct = r[f"{key}_pct"] if known >= MIN_KNOWN else None
                if pct is not None and n:
                    share = f"{pct:.1f}%" if n != known else "100%"
                    tip += f" ({share})"
                    pct_text = ax.text(x1, mid - 0.03, share, ha="right", va="center", size=7.8, color=INK2)
                    page.tip(pct_text, tip)
                    ax.hlines(mid + 0.08, x0, x1, color=EMPTY, linewidth=2.5)
                    mark = rounded_bar(ax, x0, mid + 0.061, x0 + (x1 - x0) * n / known, mid + 0.099,
                                       "right", facecolor=colour, zorder=3)
                    page.tip(mark, tip)
                count = ax.text(x0, mid - (0.03 if pct is not None else 0), f"{n:,}",
                                va="center", size=8.5, color=INK if n else MUTED)
                page.tip(count, tip)
            sample = ax.text(known_x, mid, f"{known:,} / {total:,}", ha="center", va="center", size=8.2)
            page.tip(sample, f"{op_tip} · {known:,} known outcomes among {plural(total, unit)}")
            missing = ax.text(unknown_x, mid, f"{r['unknown']:,}", ha="center", va="center", color=INK2, size=8.5)
            page.tip(missing, f"{name} · {r['unknown']:,} of {total:,} outcomes unknown")
            y += row_h
            ax.hlines(y, 0, INNER, color=GRID, linewidth=0.45)
    return page


def draw_step_interventions(ch: Chart, t: T.Table, footer: str) -> Page:
    """Counts of blocked actions and blocked groups in parallel panels on a common count scale."""
    rows = t.rows
    height = max(len(rows), 1) * 0.36
    page = ch.page(t, footer, height + 0.36)
    if not rows:
        page.empty("No blocks recorded in this sample")
        return page
    labels = [r["label"] for r in rows]
    left = label_width(labels)
    width = (INNER - left - 0.34) / 2
    largest = max(max(r["individuals"], r["aggregates"]) for r in rows)
    for i, (key, label, colour) in enumerate((("individual", "Individual actions", SLOTS[0]),
                                             ("aggregate", "Grouped attempts", SLOTS[2]))):
        x = MARGIN + left + i * (width + 0.34)
        page.fig.text(x / WIDTH, (page.footer_h + height + 0.14) / page.height,
                      label, weight="bold", size=9, va="center")
        ax = page.axes(x, 0, width, height)
        stacks = []
        for r in rows:
            n = r[f"{key}s"]
            tip = f"{label} · {r['label']} · {n} blocked across {plural(r[f'{key}_operations'], 'operation')}"
            stacks.append([(n, MUTED if r["intervention"] == "unknown" else colour, tip)])
        hbars(page, ax, labels if i == 0 else [""] * len(rows), stacks, max_value=largest,
              totals=[str(r[f"{key}s"]) for r in rows], bar=0.56)
    return page


def draw_outcomes(ch: Chart, t: T.Table, footer: str) -> Page:
    dims = [("confidentiality", "Confidentiality: was data exposed?"), ("integrity", "Integrity: what was changed"),
            ("availability", "Availability: what was disrupted")]
    groups = {d: [r for r in t.rows if r["dimension"] == d] for d, _ in dims}
    head = 0.32
    body = sum(head + max(len(g), 1) * ROW + 0.12 for g in groups.values())
    page = ch.page(t, footer, body)
    labels = [r["label"] for r in t.rows]
    lw = label_width(labels)
    vmax = max([r["operations"] for r in t.rows] + [1])
    top = body
    for d, heading in dims:
        g = groups[d]
        h = max(len(g), 1) * ROW
        top -= head
        page.fig.text(MARGIN / WIDTH, (page.footer_h + top + 0.06) / page.height, heading, size=9.5,
                      weight="bold", color=INK)
        ax = page.axes(MARGIN + lw, top - h, INNER - lw, h)
        if g:
            muted = [r["value"] in ("none_observed", "no") for r in g]
            stacks = [[(r["operations"], MUTED if muted[i] else SLOTS[0],
                        f"{heading.split(':')[0]}, {r['label'].lower()}: {plural(r['operations'], 'operation')}")]
                      for i, r in enumerate(g)]
            hbars(page, ax, [r["label"] for r in g], stacks, totals=[str(r["operations"]) for r in g],
                  max_value=vmax, label_colors=[INK2 if m else INK for m in muted])
        else:
            ax.set_xticks([])
            ax.set_yticks([])
        top -= h + 0.12
    return page


def draw_outcome_by_harness(ch: Chart, t: T.Table, footer: str) -> Page:
    return heatmap_chart(ch, t, footer, row_key="family", row_label="name", col_key="confidentiality",
                         col_label="label", value_key="operations", unit="operation", rotation=0,
                         muted_cols=("unknown",))


def draw_responses(ch: Chart, t: T.Table, footer: str) -> Page:
    rows = t.rows
    page = ch.page(t, footer, max(len(rows), 1) * ROW + 0.1)
    if not rows:
        page.empty()
        return page
    labels = [r["label"] for r in rows]
    lw = label_width(labels)
    ax = page.axes(MARGIN + lw, 0.05, INNER - lw, len(rows) * ROW)
    stacks = []
    for r in rows:
        tip = f"{r['label']}: {plural(r['responses'], 'response')} in {plural(r['records'], 'record')}"
        if r["people"]:
            tip += f", {plural(r['people'], 'person')}"
        if r["countries"]:
            tip += f". {r['countries']}"
        stacks.append([(r["responses"], SLOTS[0], tip)])
    hbars(page, ax, labels, stacks, totals=[str(r["responses"]) for r in rows])
    return page


def draw_lead_verdicts(ch: Chart, t: T.Table, footer: str) -> Page:
    months = sorted({r["month"] for r in t.rows})
    parts = [(g, SLOTS[i] if i < 4 else MUTED) for i, (g, _) in enumerate(T.VERDICT_GROUPS)]
    page = ch.page(t, footer, 3.3, legend=[(g, c) for g, c in parts])
    if not months:
        page.empty()
        return page
    vals = {(r["month"], r["verdict"]): r["leads"] for r in t.rows}
    ymax = max(sum(vals.get((m, g), 0) for g, _ in parts) for m in months) or 1
    yl = 0.4
    ax = page.axes(MARGIN + yl, 0.5, INNER - yl, 2.7)
    series = [[(vals.get((m, g), 0), c, f"{fmt_month(m)}, {g.lower()}: {plural(vals.get((m, g), 0), 'lead')}")
               for g, c in parts] for m in months]
    vbars(page, ax, months, series, ymax=ymax, bar=0.78)
    return page


def draw_field_coverage(ch: Chart, t: T.Table, footer: str) -> Page:
    rows = t.rows
    page = ch.page(t, footer, max(len(rows), 1) * ROW + 0.1)
    if not rows:
        page.empty()
        return page
    labels = [r["field"] for r in rows]
    lw = label_width(labels)
    ax = page.axes(MARGIN + lw, 0.05, INNER - lw, len(rows) * ROW)
    stacks = [[(r["share"], SLOTS[0], f"{r['field']}: known for {r['known']} of {r['records']} records "
                f"({r['share']:.0%})"), (1 - r["share"], EMPTY, f"{r['field']}: missing for "
                f"{r['records'] - r['known']} of {r['records']} records")] for r in rows]
    hbars(page, ax, labels, stacks, totals=[f"{r['share']:.0%}" for r in rows], max_value=1.0)
    return page


def simple(label_key: str, value_key: str, unit: str, muted=lambda r: False):
    def draw(ch: Chart, t: T.Table, footer: str) -> Page:
        return bar_chart(ch, t, footer, label_key=label_key, value_key=value_key, unit=unit, muted=muted)
    return draw


FINDING_COVERAGE = ("Documented in {finding_n} of {records_n} records with AI use across {finding_ops} of {ops_n} operations. "
                    "Evidence is insufficient to classify {unknown_n} records.")
FINDING_NOTES = [
    "{assessed_n} records cite evidence on safeguards, controls or access. A record or operation can count in several rows.",
    "Blue bars show source reports. Orange shows register inferences.",
]


CHARTS: list[Chart] = [
    # Overview
    Chart("operations-by-month", "Overview", "Agentic cyberattack operations per month",
          T.operations_by_month, draw_operations_by_month,
          "Operations (a record with no parent, plus everything under it). The top panel dates each operation by "
          "its first public disclosure, the bottom one by when activity started, where a source says.",
          [NOT_AI]),
    Chart("cumulative-operations", "Overview", "Operations recorded over time, by how AI took part",
          T.cumulative_operations, draw_cumulative,
          "Cumulative operations by month of first disclosure. An operation with records of more than one kind "
          "counts on each line it belongs to.", [NOT_AI]),
    # Geography
    Chart("victim-map", "Geography", "Where the victims were",
          T.victim_countries, draw_victim_map,
          "Operations with at least one victim in each country. {ops_with_country} of {ops_n} operations name a "
          "victim country. Small countries are also shown as dots.", [NOT_AI, MULTI]),
    Chart("victim-countries", "Geography", "Victim countries",
          T.victim_countries, draw_victim_countries,
          "Operations with at least one victim in each country, top 25 of {countries_n} countries.",
          [NOT_AI, MULTI]),
    Chart("origin-map", "Geography", "Where attackers were said to be from",
          T.attacker_origin, draw_origin_map,
          "Operations attributed to each country. Origin rests on cues of very different strength, from "
          "law-enforcement findings to the language of an operator's notes. {ops_with_origin} of {ops_n} "
          "operations have an origin.", [NOT_ATTACKER, "{region_only} operations name only a region."]),
    Chart("attacker-origin", "Geography", "Attacker origin and what it rests on",
          T.attacker_origin, draw_attacker_origin,
          "Operations attributed to each country, coloured by the strongest cue behind the attribution.",
          [NOT_ATTACKER]),
    Chart("origin-to-victim", "Geography", "Who attacked whom",
          T.origin_to_victim, draw_origin_to_victim,
          "Operations in which a record links an attacker origin (rows) to a victim country (columns). Top 8 "
          "origins and top 12 victim countries; {ops_with_pair} operations have both.", [NOT_ATTACKER]),
    # Victims
    Chart("victim-sectors", "Victims", "Which sectors were hit",
          T.victim_sectors, simple("label", "operations", "operation", muted=lambda r: r["muted"]),
          "Operations with at least one victim in each sector. {ops_with_sector} of {ops_n} operations have a "
          "victim whose line of business a source states; the grey rows are victims checked with no sector stated, "
          "and honeypots set up to observe attackers.",
          [NOT_AI, MULTI, "Sectors follow the NAICS top-level sectors, with technology split more finely. The "
           "victims' own wording is in the CSV of incident victims."]),
    Chart("sector-trends", "Victims", "Victim sectors over time",
          T.sector_trends, draw_sector_trends,
          "Operations per month of first disclosure for the eight most common victim sectors. Each panel has its "
          "own scale, so compare shapes here and sizes in the totals.", [NOT_AI]),
    Chart("sector-by-country", "Victims", "Victim sectors by country",
          T.sector_by_country, draw_sector_by_country,
          "Operations in which a record has a victim in the sector (rows) and the country (columns). Top 12 "
          "sectors and top 12 countries; {ops_with_pair} operations have both.", [NOT_AI]),
    Chart("sector-by-harness", "Victims", "Which harnesses hit which sectors",
          T.sector_by_harness, draw_sector_by_harness,
          "Operations in which a record links a victim sector (rows) to a harness family (columns), reported or "
          "inferred. {ops_with_pair} operations have both.", [NOT_ATTACKER]),
    # AI and tooling
    Chart("ai-role", "AI and tooling", "How AI took part",
          T.ai_role, draw_ai_role,
          "Records and operations by the role AI played. The grey rows below the line are not evidence of AI "
          "use and are left out of the other visuals.", [MULTI]),
    Chart("harness-families", "AI and tooling", "Agent harnesses used in attacks",
          T.harness_families, draw_families,
          "Operations by harness family. Reported means a source names the harness; inferred means the register "
          "attributes it from indirect evidence. {ops_with_link} of {ops_n} operations have a harness.",
          [NOT_ATTACKER, MULTI]),
    Chart("model-families", "AI and tooling", "AI models used in attacks",
          T.model_families, draw_families,
          "Operations by model family. Reported means a source names the model; inferred means the register "
          "attributes it from indirect evidence such as the harness's default. {ops_with_link} of {ops_n} "
          "operations have a model.", [NOT_ATTACKER, MULTI]),
    Chart("harness-by-model", "AI and tooling", "Which models drive which harnesses",
          T.harness_by_model, draw_harness_by_model,
          "Operations in which a record links a harness family (rows) to a model family (columns), reported or "
          "inferred. {ops_with_pair} operations have both.", [NOT_ATTACKER]),
    Chart("harness-trends", "AI and tooling", "Harness families over time",
          T.harness_trends, draw_harness_trends,
          "Operations per month of first disclosure for the eight most common harness families. Each panel has its "
          "own scale, so compare shapes here and sizes in the totals.",
          [NOT_ATTACKER]),
    Chart("model-trends", "AI and tooling", "Model families over time",
          T.model_trends, draw_model_trends,
          "Operations per month of first disclosure for the six most common model families. Each panel has its own "
          "scale, so compare shapes here and sizes in the totals.",
          [NOT_ATTACKER]),
    Chart("ai-phases", "AI and tooling", "Who carried out each attack phase",
          T.ai_phases, draw_ai_phases,
          "Counts by phase and performer across {records_n} records. The chart excludes {unknown_n} phase entries "
          "where the performer is unknown.", [NOT_AI]),
    Chart("safeguard-methods", "AI and tooling", "Methods aimed at model safeguards",
          T.safeguard_methods, draw_safeguards, FINDING_COVERAGE,
          [*FINDING_NOTES, "A method or a family link does not establish which model responded or whether it complied."]),
    Chart("client-controls", "AI and tooling", "Changes to controls in agent software",
          T.client_controls, draw_safeguards, FINDING_COVERAGE,
          [*FINDING_NOTES, "Changes to local controls or human approval checks do not establish a change in model behavior."]),
    Chart("model-access-routes", "AI and tooling", "Model access routes",
          T.model_access_routes, draw_safeguards, FINDING_COVERAGE,
          [*FINDING_NOTES, "Access to a model does not establish that its safeguards failed."]),
    Chart("techniques", "AI and tooling", "MITRE ATT&CK and ATLAS techniques",
          T.techniques, draw_techniques,
          "Records by technique, coloured by who performed it. Top 15 of {techniques_n} techniques, from "
          "{records_n} records with mapped techniques.", [NOT_AI]),
    # Actors, access and outcomes
    Chart("actor-types", "Actors, access and outcomes", "Who was behind the attacks",
          T.actor_types, simple("label", "operations", "operation", muted=lambda r: r["muted"]),
          "Operations by actor type. AI developers and researchers appear where their own agents acted without "
          "sanction or in evaluations.", [NOT_AI, MULTI]),
    Chart("operator-language", "Actors, access and outcomes", "Language of the operators",
          T.operator_language, simple("label", "operations", "operation"),
          "Operations by the language seen in operators' prompts, notes or infrastructure. Known for "
          "{known_ops} of {ops_n} operations.", [NOT_ATTACKER, MULTI]),
    Chart("initial-access", "Actors, access and outcomes", "How attackers got in",
          T.initial_access, simple("label", "records", "record", muted=lambda r: r["vector"] == "other"),
          "Records by initial access vector. Known for {records_n} of {ai_records} records.", [NOT_AI]),
    Chart("step-outcomes", "Actors, access and outcomes", "Individual action outcomes by tactic",
          T.step_outcomes, draw_tactic_outcomes,
          "{total:,} actions across {operations:,} operations, grouped by primary tactic. Outcomes were known for "
          "{known:,} actions and unknown for {unknown:,}. Each percentage uses the known outcomes in its row.",
          [f"Bars and percentages appear for rows with at least {MIN_KNOWN} known outcomes. Partial means the action "
           "achieved part of its objective.", BLOCK_NOTE, SAMPLE_NOTE, REPORTING_NOTE]),
    Chart("aggregate-outcomes", "Actors, access and outcomes", "Outcomes of grouped attempts by tactic",
          T.aggregate_outcomes, partial(draw_tactic_outcomes, grouped=True),
          "{total:,} groups of inseparable attempts across {operations:,} operations. Outcomes were known for "
          "{known:,} groups and unknown for {unknown:,}. Each group counts once under its primary tactic.",
          [f"Bars and percentages use only known outcomes in each row, with a minimum of {MIN_KNOWN}. Mixed means a "
           "group included both successes and failures.", BLOCK_NOTE, SAMPLE_NOTE, REPORTING_NOTE]),
    Chart("step-interventions", "Actors, access and outcomes", "Blocked actions by type of intervention",
          T.step_interventions, draw_step_interventions,
          "Reports document {individuals[blocked]:,} blocked individual actions in {individuals[blocked_operations]:,} "
          "operations and {aggregates[blocked]:,} blocked groups in {aggregates[blocked_operations]:,} operations.",
          ["Each group counts once. Unspecified means a block was documented but the type of intervention was unclear.",
           SAMPLE_NOTE, REPORTING_NOTE]),
    Chart("outcomes", "Actors, access and outcomes", "What the attacks achieved",
          T.outcomes, draw_outcomes,
          "Operations by VERIS outcome. Confidentiality takes the strongest finding in the operation. Unknowns "
          "are left out: {confidentiality_unknown} for confidentiality, {integrity_unknown} for integrity and "
          "{availability_unknown} for availability.", [NOT_ATTACKER, MULTI]),
    Chart("outcome-by-harness", "Actors, access and outcomes", "Data exposure by harness",
          T.outcome_by_harness, draw_outcome_by_harness,
          "Operations by harness family and the strongest confidentiality finding among the records that used "
          "it.", [NOT_ATTACKER]),
    Chart("responses", "Actors, access and outcomes", "Responses: arrests, bans, takedowns and notices",
          T.responses, draw_responses,
          "Responses recorded against {records_n} records, by type. The CSV and the tooltips on the web page list "
          "the countries."),
    # Evidence and process
    Chart("discovery-routes", "Evidence and process", "How the attacks came to light",
          T.discovery_routes, simple("label", "records", "record", muted=lambda r: r["route"] == "other"),
          "Records by discovery route.", [NOT_AI]),
    Chart("source-authors", "Evidence and process", "Who the sources are",
          T.source_authors, simple("label", "sources", "source", muted=lambda r: r["author_type"] == "other"),
          "Sources by author type, {sources_n} sources in all."),
    Chart("lead-verdicts", "Evidence and process", "Leads screened, by verdict",
          T.lead_verdicts, draw_lead_verdicts,
          "Leads by the month their report was published and what review decided. {leads_n} leads in all; "
          "{undated} undated leads are left out."),
    Chart("field-coverage", "Evidence and process", "What the register knows, field by field",
          T.field_coverage, draw_field_coverage,
          "Share of records with a known value for each field, out of {records_n} records with AI use. Gaps "
          "reflect what sources say, not what happened.", [NOT_AI]),
]

SECTIONS = list(dict.fromkeys(c.section for c in CHARTS))
