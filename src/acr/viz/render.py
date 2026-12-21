"""Drawing: one style, a page layout in inches, and the mark helpers every visual uses.

Colours follow the dataviz reference palette on a light surface. Categorical slots are
assigned in fixed order and follow the entity, never its rank; non-values (unknown,
unattributed, other) are neutral grey; magnitude uses a single-hue ramp. Every mark that
carries a number gets a tooltip (an SVG <title>), added after the SVG is written.
"""

from __future__ import annotations

import html
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from matplotlib.figure import Figure  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.patches import PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402

INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"
MUTED = "#9c9c9c"
EMPTY = "#ececec"
SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE_ORDINAL = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96"]
ORANGE_ORDINAL = ["#fb9365", "#ee7235", "#d25911", "#ad4604", "#883503"]
BLUE_SEQ = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0",
            "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]

FONT = "DejaVu Sans"
WIDTH = 8.0          # inches
MARGIN = 0.35        # left/right page margin, inches
RADIUS = 3.0         # rounded data end, points (about 4px)
GAP = 1.5            # white gap between touching fills, points

STYLE = {
    "font.family": FONT,
    "font.size": 9,
    "text.color": INK,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK2,
    "xtick.color": INK2,
    "ytick.color": INK,
    "svg.fonttype": "path",
    "svg.hashsalt": "acr-viz",
    "path.simplify": True,
    "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
}
matplotlib.rcParams.update(STYLE)


def text_width(s: str, size: float = 9, bold: bool = False) -> float:
    """Width of s in inches, measured from the glyph outlines (deterministic)."""
    if not s:
        return 0.0
    prop = FontProperties(family=FONT, weight="bold" if bold else "normal")
    return TextPath((0, 0), s, size=size, prop=prop).get_extents().width / 72


def wrap(s: str, width_in: float, size: float) -> list[str]:
    if not s:
        return []
    chars = max(20, int(width_in / (size * 0.55 / 72)))
    return textwrap.wrap(s, chars)


@dataclass
class Page:
    """A figure with a title, subtitle, optional legend row, body and notes/footer, laid out in inches."""

    slug: str
    title: str
    subtitle: str
    footer: str
    body_height: float
    notes: list[str] = field(default_factory=list)
    legend: list[tuple[str, str]] = field(default_factory=list)  # (label, colour)

    def __post_init__(self):
        inner = WIDTH - 2 * MARGIN
        self.sub_lines = wrap(self.subtitle, inner, 9)
        self.note_lines = [line for n in self.notes for line in wrap(n, inner, 7.5)]
        self.legend_rows = self._layout_legend()
        legend_h = (0.3 + 0.24 * (max(self.legend_rows) if self.legend_rows else 0)) if self.legend else 0
        self.header = 0.28 + 0.24 + 0.17 * len(self.sub_lines) + legend_h + 0.12
        self.footer_h = 0.14 * len(self.note_lines) + 0.36
        self.height = self.header + self.body_height + self.footer_h
        self.fig = Figure(figsize=(WIDTH, self.height))
        self.tips: dict[str, str] = {}
        self._n = 0
        fig, h = self.fig, self.height
        fig.text(MARGIN / WIDTH, 1 - 0.28 / h, self.title, size=13, weight="bold", color=INK, va="top")
        y = 0.28 + 0.26
        for line in self.sub_lines:
            fig.text(MARGIN / WIDTH, 1 - y / h, line, size=9, color=INK2, va="top")
            y += 0.17
        if self.legend:
            self._draw_legend(y + 0.06)
        y = self.footer_h - 0.12
        for line in self.note_lines:
            fig.text(MARGIN / WIDTH, y / h, line, size=7.5, color=INK2, va="top")
            y -= 0.14
        fig.text(MARGIN / WIDTH, 0.12 / h, self.footer, size=7, color=MUTED, va="bottom")

    def _layout_legend(self) -> list[int]:
        """Row index of each legend item, wrapping at the page width."""
        rows, x, row = [], MARGIN, 0
        for text, _ in self.legend:
            w = 0.17 + text_width(text, 8.5)
            if x > MARGIN and x + w > WIDTH - MARGIN:
                row, x = row + 1, MARGIN
            rows.append(row)
            x += w + 0.3
        return rows

    def _draw_legend(self, top: float) -> None:
        x, last_row = MARGIN, 0
        for (text, colour), row in zip(self.legend, self.legend_rows):
            if row != last_row:
                x, last_row = MARGIN, row
            y = 1 - (top + 0.1 + 0.24 * row) / self.height
            self.fig.patches.append(Rectangle((x / WIDTH, y - 0.055 / self.height), 0.12 / WIDTH, 0.12 / self.height,
                                              transform=self.fig.transFigure, facecolor=colour, edgecolor="none"))
            self.fig.text((x + 0.17) / WIDTH, y, text, size=8.5, color=INK, va="center")
            x += 0.17 + text_width(text, 8.5) + 0.3

    def axes(self, left: float, bottom: float, width: float, height: float):
        """Axes at a rectangle given in inches, measured inside the body (bottom-left origin)."""
        b = self.footer_h + bottom
        ax = self.fig.add_axes((left / WIDTH, b / self.height, width / WIDTH, height / self.height))
        ax.set_facecolor("none")
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0)
        ax._acr_size = (width, height)
        return ax

    def tip(self, artist, text: str) -> None:
        self._n += 1
        gid = f"t-{self.slug}-{self._n}"
        artist.set_gid(gid)
        self.tips[gid] = text

    def empty(self, message: str = "No data yet") -> None:
        self.fig.text(0.5, (self.footer_h + self.body_height / 2) / self.height, message, ha="center",
                      va="center", size=10, color=INK2)


def save(page: Page, out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    svg = out / f"{page.slug}.svg"
    png = out / f"{page.slug}.png"
    page.fig.savefig(svg, format="svg", metadata={"Date": None, "Creator": None})
    text = svg.read_text(encoding="utf-8")

    def add_title(m: re.Match) -> str:
        tip = page.tips.get(m.group(2))
        return m.group(1) + (f"<title>{html.escape(tip)}</title>" if tip else "")

    text = re.sub(r'(<g id="(t-[^"]+)"[^>]*>)', add_title, text)
    svg.write_text(text, encoding="utf-8")
    page.fig.savefig(png, format="png", dpi=200, metadata={"Software": None})
    return {"svg": svg, "png": png}


# --- Marks ----------------------------------------------------------------------------------------

def _scale(ax) -> tuple[float, float]:
    """Points per data unit in x and y, from the axes' size and limits."""
    w, h = ax._acr_size
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    return w * 72 / abs(x1 - x0), h * 72 / abs(y1 - y0)


def rounded_bar(ax, x0: float, y0: float, x1: float, y1: float, end: str | None, **kw) -> PathPatch:
    """A rectangle with its data end ('right' or 'top') rounded, or square when end is None."""
    sx, sy = _scale(ax)
    rx = min(RADIUS / sx, abs(x1 - x0) / 2)
    ry = min(RADIUS / sy, abs(y1 - y0) / 2)
    M, L, C, Z = MPath.MOVETO, MPath.LINETO, MPath.CURVE3, MPath.CLOSEPOLY
    if end == "right":
        verts = [(x0, y0), (x1 - rx, y0), (x1, y0), (x1, y0 + ry), (x1, y1 - ry), (x1, y1), (x1 - rx, y1),
                 (x0, y1), (x0, y0)]
        codes = [M, L, C, C, L, C, C, L, Z]
    elif end == "top":
        verts = [(x0, y0), (x1, y0), (x1, y1 - ry), (x1, y1), (x1 - rx, y1), (x0 + rx, y1), (x0, y1),
                 (x0, y1 - ry), (x0, y0)]
        codes = [M, L, L, C, C, L, C, C, Z]
    else:
        verts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        codes = [M, L, L, L, Z]
    patch = PathPatch(MPath(verts, codes), **{"linewidth": 0, "edgecolor": "none", **kw})
    ax.add_patch(patch)
    return patch


def hbars(page: Page, ax, labels: list[str], stacks: list[list[tuple[float, str, str]]], *,
          totals: list[str] | None = None, max_value: float | None = None, label_colors: list[str] | None = None,
          bar: float = 0.62) -> None:
    """Horizontal bars, top to bottom. stacks[i] is a list of (value, colour, tooltip) segments."""
    n = len(labels)
    vmax = max_value or max([sum(v for v, _, _ in s) for s in stacks] + [1])
    w, _ = ax._acr_size
    pad = max([text_width(t, 8.5) for t in (totals or [])] + [0.2]) + 0.1
    ax.set_xlim(0, vmax * w / max(w - pad, 0.5))
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_xticks([])
    ax.set_yticks(range(n))
    ax.set_yticklabels(labels, size=9)
    for i, tick in enumerate(ax.get_yticklabels()):
        tick.set_color((label_colors or [INK] * n)[i])
    ax.tick_params(axis="y", pad=6)
    ax.axvline(0, color=GRID, linewidth=0.8, zorder=0)
    gap = GAP / _scale(ax)[0]
    for i, segs in enumerate(stacks):
        left = 0.0
        live = [k for k, (v, _, _) in enumerate(segs) if v > 0]
        for k, (v, colour, tip) in enumerate(segs):
            if v <= 0:
                continue
            last = k == live[-1]
            right = left + v if last else max(left + v - gap, left + v * 0.5)
            p = rounded_bar(ax, left, i - bar / 2, right, i + bar / 2, "right" if last else None, facecolor=colour)
            page.tip(p, tip)
            left += v
        if totals and totals[i]:
            ax.annotate(totals[i], (left, i), xytext=(4, 0), textcoords="offset points", va="center", ha="left",
                        size=8.5, color=INK)


def month_ticks(ax, months: list[str], every: int | None = None) -> None:
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    every = every or (1 if len(months) <= 14 else 3)
    ticks, labels = [], []
    for i, m in enumerate(months):
        y, mo = m.split("-")
        if (int(mo) - 1) % every == 0 or len(months) <= 14:
            ticks.append(i)
            labels.append(f"{names[int(mo) - 1]}\n{y}" if mo == "01" or not labels else names[int(mo) - 1])
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, size=7.5, color=INK2)


def vbars(page: Page, ax, months: list[str], series: list[list[tuple[float, str, str]]], *, ymax: float,
          bar: float = 0.72, label_peak: bool = True, tick_every: int | None = None, grid: bool = True) -> None:
    """Monthly vertical bars; series[i] is the stack of (value, colour, tooltip) for month i."""
    n = len(months)
    ax.set_xlim(-0.6, n - 0.4)
    ax.set_ylim(0, ymax * 1.12)
    if grid:
        ax.yaxis.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", labelsize=7.5, labelcolor=INK2)
    else:
        ax.set_yticks([])
    ax.axhline(0, color=INK2, linewidth=0.6)
    month_ticks(ax, months, tick_every)
    peak = max(range(n), key=lambda i: (sum(v for v, _, _ in series[i]), -i)) if n else None
    gap = GAP / _scale(ax)[1]
    for i, segs in enumerate(series):
        bottom = 0.0
        live = [k for k, (v, _, _) in enumerate(segs) if v > 0]
        for k, (v, colour, tip) in enumerate(segs):
            if v <= 0:
                continue
            last = k == live[-1]
            top = bottom + v if last else max(bottom + v - gap, bottom + v * 0.5)
            p = rounded_bar(ax, i - bar / 2, bottom, i + bar / 2, top, "top" if last else None, facecolor=colour)
            page.tip(p, tip)
            bottom += v
        if label_peak and i == peak and bottom > 0:
            ax.annotate(f"{int(bottom)}", (i, bottom), xytext=(0, 2), textcoords="offset points", ha="center",
                        va="bottom", size=7.5, color=INK)


def heatmap(page: Page, ax, rows: list[str], cols: list[str], values: list[list[float]], tips: list[list[str]],
            *, ramp: list[str] = BLUE_SEQ, col_rotation: float = 35, muted_cols: tuple[int, ...] = ()) -> None:
    """Cells shaded by value on a one-hue ramp; columns in muted_cols (non-values such as unknown) stay grey."""
    nr, nc = len(rows), len(cols)
    ax.set_xlim(-0.5, nc - 0.5)
    ax.set_ylim(nr - 0.5, -0.5)
    vmax = max([v for i, row in enumerate(values) for j, v in enumerate(row) if j not in muted_cols] + [1])
    for i in range(nr):
        for j in range(nc):
            v = values[i][j]
            if j in muted_cols:
                colour, ink = ("#e3e3e3", INK) if v > 0 else ("#f6f6f6", MUTED)
            elif v > 0:
                step = min(len(ramp) - 1, 2 + int((len(ramp) - 3) * (v / vmax) ** 0.6))
                colour = ramp[step]
                ink = SURFACE if step >= 7 else INK
            else:
                colour, ink = "#f6f6f6", MUTED
            r = Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=colour, edgecolor=SURFACE, linewidth=GAP)
            ax.add_patch(r)
            page.tip(r, tips[i][j])
            ax.text(j, i, f"{int(v)}" if v else "·", ha="center", va="center", size=8, color=ink)
    ax.set_yticks(range(nr))
    ax.set_yticklabels(rows, size=8.5)
    ax.set_xticks(range(nc))
    ax.xaxis.tick_top()
    ax.set_xticklabels(cols, size=8, rotation=col_rotation, ha="left" if col_rotation else "center",
                       rotation_mode="anchor", color=INK)


def end_labels(ax, ends: list[tuple[float, str, str]], x: float, min_gap: float) -> None:
    """Labels at line ends, nudged apart so none overlap. ends: (y, text, colour)."""
    placed: list[float] = []
    for y, text, colour in sorted(ends, key=lambda e: e[0]):
        y2 = max([y] + [p + min_gap for p in placed[-1:]])
        placed.append(y2)
        ax.text(x, y2, text, va="center", ha="left", size=8.5, color=INK)
        if abs(y2 - y) > min_gap * 0.2:
            ax.plot([x - 0.1, x - 0.05], [y, y2], color=colour, linewidth=0.6, clip_on=False)
