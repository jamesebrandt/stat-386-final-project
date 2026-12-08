"""Matplotlib helpers for the report figures (consistent colors, thin marks, quiet axes).

Colors follow a colorblind-checked categorical order. Scatter plots and maps use at most
the first three colors; bar and line charts may use more.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .geo import UTAH_POLYGON

COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
TEXT, TEXT2, GRID, MUTED = "#191919", "#666666", "#e3e3e3", "#c4c4c4"


def set_style() -> None:
    """Apply the project's matplotlib style (call once per notebook/script)."""
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight", "figure.facecolor": "white",
        "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelcolor": TEXT2, "axes.edgecolor": GRID, "axes.linewidth": 1, "text.color": TEXT,
        "xtick.color": TEXT2, "ytick.color": TEXT2, "xtick.labelsize": 9, "ytick.labelsize": 9,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 9,
        "lines.linewidth": 2, "lines.solid_capstyle": "round",
    })


def save(fig, name: str, out_dir: str | Path) -> Path:
    """Save ``fig`` as ``out_dir/name.png`` and return the path."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name}.png"
    fig.savefig(path)
    return path


def plot_rates(tables: dict[str, pd.DataFrame], ax=None, ylabel: str = "Share matched", label_ends: bool = True):
    """Dot-and-whisker chart of rates by group for one or more series.

    ``tables`` maps a series name to a :func:`firelink.rate_table` result (same index order).
    Each series gets a line through its dots and 95% interval whiskers; names are written at
    the right end of each line.
    """
    ax = ax or plt.gca()
    names = list(tables)
    first = tables[names[0]]
    x = np.arange(len(first))
    width = 0.12 * (len(names) - 1)
    for j, (name, t) in enumerate(tables.items()):
        xs = x + (j - (len(names) - 1) / 2) * (width / max(len(names) - 1, 1))
        c = COLORS[j]
        ax.vlines(xs, t["lo"] * 100, t["hi"] * 100, color=c, lw=1.2, alpha=0.6)
        ax.plot(xs, t["rate"] * 100, color=c, lw=2, marker="o", ms=6, mec="white", mew=1.5, label=name)
        if label_ends:
            ax.annotate(name, (xs[-1], t["rate"].iloc[-1] * 100), xytext=(8, 0), textcoords="offset points",
                        va="center", fontsize=9, color=TEXT)
    ax.set_xticks(x, [str(i) for i in first.index])
    ax.set_ylabel(ylabel)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="x", visible=False)
    return ax


def draw_utah(ax, color: str = MUTED, fill: str | None = "#fafafa") -> None:
    """Draw Utah's outline on ``ax`` with equal-area-ish aspect for 39 N."""
    xs, ys = UTAH_POLYGON.exterior.xy
    if fill:
        ax.fill(xs, ys, color=fill, zorder=0)
    ax.plot(xs, ys, color=color, lw=1, zorder=1)
    ax.set_aspect(1 / np.cos(np.radians(39.5)))
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.grid(False)


def plot_polygon(ax, geom, **kw) -> None:
    """Outline a shapely Polygon/MultiPolygon on ``ax``."""
    polys = getattr(geom, "geoms", [geom])
    for p in polys:
        if p.geom_type != "Polygon":
            continue
        x, y = p.exterior.xy
        ax.plot(x, y, **kw)
