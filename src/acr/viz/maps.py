"""World choropleths: binned counts per country on the committed Natural Earth basemap."""

from __future__ import annotations

from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path as MPath

from .basemap import basemap_key, load_basemap
from .render import EMPTY, SURFACE, Page

BINS = [(1, 1), (2, 4), (5, 9), (10, 24), (25, None)]
SMALL_KM2 = 25_000  # countries smaller than this get a dot as well as their outline


def bin_label(lo: int, hi: int | None) -> str:
    if hi is None:
        return f"{lo}+"
    return str(lo) if lo == hi else f"{lo}\u2013{hi}"


def bin_index(n: int) -> int | None:
    for i, (lo, hi) in enumerate(BINS):
        if n >= lo and (hi is None or n <= hi):
            return i
    return None


def _polygons(geom):
    if hasattr(geom, "exterior"):
        yield geom
    else:
        for part in getattr(geom, "geoms", []):
            yield from _polygons(part)


def _path(geom) -> MPath:
    verts, codes = [], []
    for poly in _polygons(geom):
        for ring in [poly.exterior, *poly.interiors]:
            xy = list(ring.coords)
            verts += xy
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(xy) - 2) + [MPath.CLOSEPOLY]
    return MPath(verts, codes)


def map_aspect() -> float:
    g = load_basemap()
    x0, y0, x1, y1 = g.total_bounds
    return (y1 - y0) / (x1 - x0)


def choropleth(page: Page, ax, counts: dict[str, int], ramp: list[str], unit: str, names: dict[str, str]) -> None:
    g = load_basemap()
    x0, y0, x1, y1 = g.total_bounds
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    keyed = {basemap_key(k): (k, n) for k, n in counts.items()}
    w_in, _ = ax._acr_size
    dot_r = 3.6 / 72 * (x1 - x0) / w_in
    dots = []
    for row in g.itertuples():
        code, n = keyed.get(row.iso3, (row.iso3, 0))
        b = bin_index(n)
        colour = ramp[b] if b is not None else EMPTY
        patch = PathPatch(_path(row.geometry), facecolor=colour, edgecolor=SURFACE, linewidth=0.25)
        ax.add_patch(patch)
        name = names.get(code) or row.name
        page.tip(patch, f"{name}: {n} {unit}" if n else f"{name}: none recorded")
        if n and row.km2 < SMALL_KM2:
            p = row.geometry.representative_point()
            dots.append((p.x, p.y, colour, f"{name}: {n} {unit}"))
    for x, y, colour, tip in dots:
        c = Circle((x, y), dot_r, facecolor=colour, edgecolor=SURFACE, linewidth=0.8, zorder=3)
        ax.add_patch(c)
        page.tip(c, tip)
