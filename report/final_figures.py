"""Figures for the final report and the two final slides, in the colors and font of the course templates.

    python report/final_figures.py OUTDIR      # writes the PNGs to OUTDIR, to check them on their own

Every number is read from the summary files in report/figures/. The functions take the printed size in inches, so the
font sizes below are the sizes on the page or slide.
"""
import csv
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "figures")
ICONS = os.path.join(HERE, "..", "slides", "figures", "icons")  # Lucide icons, written by slides/src/export_icons.js
NAVY, RUST, TEAL, INK, GRAY, FAINT, RULE = "#1C3557", "#B5431F", "#2E8A80", "#1F2937", "#6B7280", "#9AA0A6", "#C9CED6"
TEALSOFT, PANEL = "#BFE0DB", "#F3F5F8"
X = "×"
DS = [("books_200M_uint64", "books"), ("fb_200M_uint64", "fb"), ("osm_cellids_200M_uint64", "osm"),
      ("wiki_ts_200M_uint64", "wiki")]
LEARNED = {"rmi": "RMI", "pgm": "PGM-index", "radixspline": "RadixSpline"}
NONLEARNED = ("binary_search", "binary_search_branchless", "interpolation", "eytzinger", "btree")


def style():
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 7.5,
        "axes.labelsize": 7.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "axes.edgecolor": GRAY,
        "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": GRAY, "text.color": INK, "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "mathtext.fontset": "custom", "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold"})


def sosd_rows():
    with open(os.path.join(SRC, "objective1", "wp12_summary.csv")) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("bytes", "mean_ns", "mean_spread", "build_ms", "n"):
            r[k] = float(r[k])
    return rows


def best(rows, ds, idxs, limit=float("inf")):
    """Fastest setting (by mean) among the index families `idxs` on one dataset, within `limit` bytes."""
    return min((r for r in rows if r["dataset"] == ds and r["index"] in idxs and r["bytes"] <= limit),
               key=lambda r: r["mean_ns"])


def fb_best():
    out = {}
    with open(os.path.join(SRC, "objective1", "wp12_fb_outliers.csv")) as f:
        for r in csv.DictReader(f):
            k = (r["condition"], r["index"])
            out[k] = min(out.get(k, 1e18), float(r["mean_ns"]))
    return out


# ------------------------------------------------------------------------------------------- approach diagram
def icon_rgba(name, color):
    """A Lucide icon from slides/figures/icons/ (black on transparent) recolored, as an RGBA array."""
    import numpy as np
    from PIL import Image
    alpha = np.asarray(Image.open(os.path.join(ICONS, name + ".png")).convert("RGBA"))[:, :, 3]
    rgb = [int(color.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)]
    out = np.zeros(alpha.shape + (4,), dtype=np.uint8)
    out[:, :, :3] = rgb
    out[:, :, 3] = alpha
    return out


def save_icon(name, color, path):
    from PIL import Image
    Image.fromarray(icon_rgba(name, color)).save(path)


def put_icon(ax, name, cx, cy, size, color, disc=None, zorder=7):
    """Draw an icon centered at (cx, cy), `size` inches wide, optionally on a soft disc."""
    limits = ax.get_xlim(), ax.get_ylim()
    if disc:
        ax.add_patch(Circle((cx, cy), size * 0.86, fc=disc, ec="none", zorder=zorder - 1))
    ax.imshow(icon_rgba(name, color), extent=(cx - size / 2, cx + size / 2, cy - size / 2, cy + size / 2),
              aspect="auto", interpolation="lanczos", zorder=zorder)
    ax.set_xlim(limits[0])
    ax.set_ylim(limits[1])


def _cdf(t):
    s = lambda v: 1 / (1 + math.exp(-v))
    raw = lambda v: 0.55 * s((v - 0.3) * 9) + 0.45 * s((v - 0.75) * 12) + 0.12 * v
    return (raw(t) - raw(0)) / (raw(1) - raw(0))


def approach(path, w=4.6, h=2.85):
    """The general approach in one picture: the four steps of a lookup, and what the model looks like."""
    fig = plt.figure(figsize=(w, h), dpi=300)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")

    # the four steps, left to right
    steps = (("key", "key", "input, 64-bit", PANEL, RULE, INK, NAVY),
             ("model", "model f(key)", "labels = positions", TEAL, TEAL, "white", "#FFFFFF"),
             ("window", "window p ± ε", "ε = largest build error", "#E9F4F2", TEAL, INK, TEAL),
             ("position", "position", "exact output", PANEL, RULE, INK, NAVY))
    m, gap = 0.16, 0.30
    bw = (w - 2 * m - (len(steps) - 1) * gap) / len(steps)
    stacked = bw < 1.15                  # narrow boxes (the slide): icon above the label; wide ones: icon beside it
    bh = 0.58 if stacked else 0.40
    by = h - 0.12 - bh
    for i, (icon, title, sub, fill, edge, color, tint) in enumerate(steps):
        x = m + i * (bw + gap)
        ax.add_patch(FancyBboxPatch((x, by), bw, bh, boxstyle="round,pad=0,rounding_size=0.06", fc=fill, ec=edge, lw=0.9))
        if stacked:
            put_icon(ax, icon, x + bw / 2, by + bh - 0.19, 0.22, tint)
            ax.text(x + bw / 2, by + 0.14, title, ha="center", va="center", fontsize=8.5, fontweight="bold", color=color)
        else:
            put_icon(ax, icon, x + 0.24, by + bh / 2, 0.22, tint)
            ax.text(x + 0.40 + (bw - 0.40) / 2, by + bh / 2, title, ha="center", va="center", fontsize=8.5,
                    fontweight="bold", color=color)
        ax.text(x + bw / 2, by - 0.07, sub, ha="center", va="top", fontsize=6.6, color=GRAY)
        ax.add_patch(Circle((x + 0.02, by + bh - 0.01), 0.085, fc=RUST, ec="white", lw=0.8, zorder=5))
        ax.text(x + 0.02, by + bh - 0.014, str(i + 1), ha="center", va="center", fontsize=6.5, fontweight="bold",
                color="white", zorder=6)
        if i:
            ax.annotate("", xy=(x - 0.03, by + bh / 2), xytext=(x - gap + 0.03, by + bh / 2),
                        arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=8))

    # the model: the positions of the keys (dots) and the line that predicts them
    x0, x1, y0, y1 = 0.42, w - 0.30, 0.60, by - 0.36
    P = lambda t, v: (x0 + t * (x1 - x0), y0 + v * (y1 - y0))
    ax.plot([x0, x0], [y0, y1 + 0.04], color=GRAY, lw=0.8)
    ax.plot([x0, x1 + 0.04], [y0, y0], color=GRAY, lw=0.8)
    seed, pts = 11, []
    for i in range(52):
        seed = (seed * 1664525 + 1013904223) % 4294967296
        t = (i + 0.3 + 0.4 * seed / 4294967296) / 52
        pts.append(P(t, _cdf(t)))
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=5, color=FAINT, zorder=2, linewidths=0)
    q = 0.5
    a, b = P(0.20, _cdf(q) - 0.36), P(0.80, _cdf(q) + 0.36)
    ax.plot([a[0], b[0]], [a[1], b[1]], color=TEAL, lw=2.2, solid_capstyle="round", zorder=3)
    px, py = P(q, _cdf(q))
    strip_y, cell = 0.30, 0.105
    ax.plot([x0, px], [py, py], color=RUST, lw=0.9, ls=(0, (3, 2)), zorder=3)
    ax.annotate("", xy=(px, strip_y + cell + 0.02), xytext=(px, py),
                arrowprops=dict(arrowstyle="-|>", color=RUST, lw=0.9, ls=(0, (3, 2)), shrinkA=0, shrinkB=0, mutation_scale=7))
    ax.add_patch(Circle((px, py), 0.045, fc=RUST, ec="white", lw=0.9, zorder=6))
    ax.text(x0 + 0.06, py + 0.04, "predicted position p", fontsize=7, color=RUST, fontweight="bold", va="bottom")
    ax.text(px - 0.06, y0 - 0.05, "key", fontsize=7, color=RUST, fontweight="bold", ha="right", va="top")
    ax.text(b[0] + 0.05, b[1], "model f(key)", fontsize=7, color=TEAL, fontweight="bold", va="center")
    ax.text(x1, y0 + 0.05, "sorted keys", fontsize=6.6, color=GRAY, ha="right", va="bottom")
    ax.text(x0 + 0.05, y1 + 0.02, "position", fontsize=6.6, color=GRAY, ha="left", va="center")

    # the sorted array under the plot: only the window around p is searched
    n = 37
    g = 0.022
    cw = (x1 - x0 - (n - 1) * g) / n
    hit = n // 2
    for i in range(n):
        fill, edge = ("white", RULE) if abs(i - hit) > 3 else (TEALSOFT, TEALSOFT)
        if i == hit:
            fill = edge = RUST
        ax.add_patch(Rectangle((x0 + i * (cw + g), strip_y), cw, cell, fc=fill, ec=edge, lw=0.6))
    ax.text(px, strip_y - 0.06, "search only this window (p ± ε)", fontsize=7, color=TEAL, fontweight="bold",
            ha="center", va="top")
    ax.text(x0, strip_y - 0.06, "sorted array", fontsize=6.6, color=GRAY, ha="left", va="top")
    fig.savefig(path)
    plt.close(fig)


def _points(n, P, seed):
    pts = []
    for i in range(n):
        seed = (seed * 1664525 + 1013904223) % 4294967296
        t = (i + 0.3 + 0.4 * seed / 4294967296) / n
        pts.append(P(t, _cdf(t)))
    return pts


def _strip(ax, x0, x1, y, cell, n, hit, window, on):
    """A sorted array drawn as n cells; `window` cells on each side of `hit` are the ones a learned index searches."""
    g = 0.03
    cw = (x1 - x0 - (n - 1) * g) / n
    for i in range(n):
        fill, edge = ("white", RULE) if abs(i - hit) > window else (TEALSOFT, TEALSOFT)
        if i == hit:
            fill = edge = on
        ax.add_patch(Rectangle((x0 + i * (cw + g), y), cw, cell, fc=fill, ec=edge, lw=0.7))
    return x0 + hit * (cw + g) + cw / 2


def architecture(path, w=12.43, h=4.55):
    """The opening slide: how a B+tree and a learned index each find a key. Schematic, not measured data."""
    fig = plt.figure(figsize=(w, h), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    mid = w / 2
    ax.plot([mid, mid], [0.15, h - 0.1], color=RULE, lw=0.9)
    strip_y, cell = 1.34, 0.17

    # ---- left: a B+tree follows pointers, one dependent memory read per level
    L0, L1 = 0.2, mid - 0.4
    span = L1 - L0
    put_icon(ax, "tree", L0 + 0.22, h - 0.26, 0.26, NAVY, disc="#E6EBF2")
    ax.text(L0 + 0.56, h - 0.26, "B+tree: follow the pointers", fontsize=15, fontweight="bold", color=NAVY, va="center")
    cx = L0 + span / 2

    def node(c, y, nw, on, keys):
        x = c - nw / 2
        ax.add_patch(FancyBboxPatch((x, y), nw, 0.34, boxstyle="round,pad=0,rounding_size=0.05", fc=NAVY if on else "white",
                                    ec=NAVY if on else RULE, lw=1.1, zorder=3))
        for k in range(1, keys):
            ax.plot([x + nw * k / keys] * 2, [y + 0.07, y + 0.27], color="#8FA3BF" if on else RULE, lw=0.9, zorder=4)

    def hop(x, y, k):
        ax.add_patch(Circle((x, y), 0.135, fc="white", ec=NAVY, lw=1.3, zorder=6))
        ax.text(x, y - 0.005, str(k), ha="center", va="center", fontsize=10.5, fontweight="bold", color=NAVY, zorder=7)

    ry, iy, ly = 3.55, 2.78, 2.01
    inner = [cx - span * 0.32, cx, cx + span * 0.32]
    leaves = [L0 + span * (0.08 + 0.168 * i) for i in range(6)]
    for i, c in enumerate(inner):
        ax.plot([cx, c], [ry, iy + 0.34], color=NAVY if i == 1 else RULE, lw=2.0 if i == 1 else 1.0, zorder=2)
    for i, c in enumerate(leaves):
        ax.plot([inner[i // 2], c], [iy, ly + 0.34], color=NAVY if i == 3 else RULE, lw=2.0 if i == 3 else 1.0, zorder=2)
    node(cx, ry, 1.55, True, 4)
    for i, c in enumerate(inner):
        node(c, iy, 1.35, i == 1, 4)
    for i, c in enumerate(leaves):
        node(c, ly, 0.8, i == 3, 3)
    hx = _strip(ax, L0 + 0.1, L1 - 0.1, strip_y, cell, 33, 21, -1, NAVY)
    ax.annotate("", xy=(hx, strip_y + cell + 0.03), xytext=(leaves[3], ly),
                arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.0, shrinkA=0, shrinkB=0, mutation_scale=12), zorder=2)
    hop(cx, (ry + iy + 0.34) / 2, 1)
    hop((inner[1] + leaves[3]) / 2, (iy + ly + 0.34) / 2, 2)
    hop((leaves[3] + hx) / 2, (ly + strip_y + cell) / 2, 3)
    ax.text(L0 + 0.1, strip_y - 0.1, "sorted keys", fontsize=10.5, color=GRAY, va="top")
    ax.text(L0, 0.80, "Each level is a memory read that depends on the one before it.", fontsize=12, color=INK, va="center")
    put_icon(ax, "memory", L0 + 0.16, 0.42, 0.28, NAVY)
    ax.text(L0 + 0.44, 0.42, "8 to 10 dependent reads from DRAM at 100M keys", fontsize=14, fontweight="bold", color=NAVY,
            va="center")

    # ---- right: a learned index predicts the position, then searches a small window
    R0, R1 = mid + 0.4, w - 0.2
    put_icon(ax, "learned", R0 + 0.22, h - 0.26, 0.26, TEAL, disc="#E3F1EF")
    ax.text(R0 + 0.56, h - 0.26, "Learned index: predict, then search", fontsize=15, fontweight="bold", color=TEAL,
            va="center")
    x0, x1, y0, y1 = R0 + 0.25, R1 - 0.15, 1.86, 3.85
    P = lambda t, v: (x0 + t * (x1 - x0), y0 + v * (y1 - y0))
    ax.plot([x0, x0], [y0, y1 + 0.08], color=GRAY, lw=1.0)
    ax.plot([x0, x1 + 0.06], [y0, y0], color=GRAY, lw=1.0)
    pts = _points(60, P, 5)
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=13, color=FAINT, zorder=2, linewidths=0)
    q = 0.5
    a, b = P(0.18, _cdf(q) - 0.40), P(0.82, _cdf(q) + 0.40)
    ax.plot([a[0], b[0]], [a[1], b[1]], color=TEAL, lw=3.4, solid_capstyle="round", zorder=3)
    px, py = P(q, _cdf(q))
    n = 33
    g = 0.03
    cw = (x1 - x0 - (n - 1) * g) / n
    left = px - (n // 2) * (cw + g) - cw / 2
    _strip(ax, left, left + n * (cw + g) - g, strip_y, cell, n, n // 2, 3, RUST)
    ax.plot([x0, px], [py, py], color=RUST, lw=1.3, ls=(0, (3, 2)), zorder=3)
    ax.annotate("", xy=(px, strip_y + cell + 0.03), xytext=(px, py),
                arrowprops=dict(arrowstyle="-|>", color=RUST, lw=1.3, ls=(0, (3, 2)), shrinkA=0, shrinkB=0, mutation_scale=11))
    ax.add_patch(Circle((px, py), 0.075, fc=RUST, ec="white", lw=1.3, zorder=6))
    ax.text(x0 + 0.1, py + 0.07, "predicted position", fontsize=11.5, color=RUST, fontweight="bold", va="bottom")
    ax.text(px - 0.1, y0 - 0.09, "key", fontsize=11.5, color=RUST, fontweight="bold", ha="right", va="top")
    ax.text(b[0] - 0.15, b[1] + 0.12, "model f(key)", fontsize=11.5, color=TEAL, fontweight="bold", ha="right", va="bottom")
    ax.text(x1, y0 + 0.08, "sorted keys", fontsize=10.5, color=GRAY, ha="right", va="bottom")
    ax.text(px + 0.75, strip_y + cell + 0.12, "search only this window", fontsize=11.5, color=TEAL, fontweight="bold",
            ha="left", va="bottom")
    ax.text(R0, 0.80, "The model predicts the position. A short search around it finds the key.", fontsize=12,
            color=INK, va="center")
    put_icon(ax, "memory", R0 + 0.16, 0.42, 0.28, TEAL)
    ax.text(R0 + 0.44, 0.42, "2 to 6 dependent reads from DRAM at 100M keys", fontsize=14, fontweight="bold", color=TEAL,
            va="center")
    put_icon(ax, "key", px - 0.62, y0 - 0.2, 0.2, RUST)
    put_icon(ax, "window", px + 0.58, strip_y + cell + 0.25, 0.22, TEAL)
    fig.savefig(path)
    plt.close(fig)


# -------------------------------------------------------------------------------------------------- main plot
def main_plot(path, w=4.8, h=2.53):
    """Default, best non-ML baseline, ours, and the oracle on the same axes (report Table 3)."""
    rows = sosd_rows()
    lb = [best(rows, d, ["binary_search"])["mean_ns"] for d, _ in DS]
    tuned = [best(rows, d, NONLEARNED) for d, _ in DS]
    ours = [best(rows, d, LEARNED) for d, _ in DS]
    oracle = [best(rows, d, ["oracle"])["mean_ns"] for d, _ in DS]
    assert all(t["index"] == "eytzinger" for t in tuned)
    fig, ax = plt.subplots(figsize=(w, h), dpi=300)
    bw = 0.2
    series = (("Default: std::lower_bound", lb, FAINT), ("Best non-ML: Eytzinger layout", [t["mean_ns"] for t in tuned], NAVY),
              ("Ours: best learned index", [o["mean_ns"] for o in ours], TEAL), ("Oracle", oracle, RUST))
    for k, (name, vals, color) in enumerate(series):
        xs = [i + (k - 1.5) * bw for i in range(len(DS))]
        ax.bar(xs, vals, bw * 0.9, color=color, label=name)
        for x, v in zip(xs, vals):
            ax.text(x, v + 9, "%.0f" % v, ha="center", va="bottom", fontsize=6.3, color=INK)
    for i, (t, o) in enumerate(zip(tuned, ours)):
        r = t["mean_ns"] / o["mean_ns"]
        ax.text(i, max(t["mean_ns"], o["mean_ns"]) + 60, "%.2f%s" % (r, X), ha="center", va="bottom", fontsize=8.5,
                fontweight="bold", color=TEAL if r > 1 else RUST)
    ax.set_xticks(range(len(DS)))
    ax.set_xticklabels(["%s\n%s" % (lab, LEARNED[o["index"]]) for (_, lab), o in zip(DS, ours)])
    ax.set_xlabel("SOSD dataset (200M keys) and its best learned index")
    ax.set_ylabel("Mean lookup latency (ns)")
    ax.set_ylim(0, 880)
    ax.set_xlim(-0.5, len(DS) - 0.5)
    ax.yaxis.grid(True, color="#E7EAEE", lw=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4 if w > 5.5 else 2, columnspacing=1.2,
              handlelength=1.2, handletextpad=0.5, borderaxespad=0.2)
    fig.tight_layout(pad=0.4)
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------------------------------------------ fb outliers
def fb_outliers(path, w=6.5, h=2.0):
    """fb: the RMI root with and without the 20 large keys, and what removing them does to latency."""
    with open(os.path.join(SRC, "objective1", "fb_root_model.json")) as f:
        m = json.load(f)
    L, n = m["kept"]["leaves"], m["kept"]["n"]
    big = m["keys_at_or_above_cut"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(w, h), dpi=300, gridspec_kw={"width_ratios": [1.5, 1]})
    xs = [2.0 ** (e / 8) for e in range(28 * 8, 64 * 8 + 1)]
    line = lambda c: [min(1.0, max(0.0, (m[c]["slope"] * x + m[c]["intercept"]) / L)) for x in xs]
    xr = [x for x in xs if x <= m["largest_key_below_cut"] * 1.02]
    a.plot(m["sample_keys"], [r / n for r in m["sample_ranks"]], color=NAVY, lw=2.4, label="Keys of fb (true position)", zorder=3)
    a.scatter(big, [1.0] * len(big), s=11, color=NAVY, zorder=4, clip_on=False)
    a.plot(xs, line("kept"), color=RUST, lw=1.6, label="Root model fitted to all keys", zorder=2)
    a.plot(xr, line("removed")[:len(xr)], color=TEALSOFT, lw=1.1, ls=(0, (3, 2)), label="Root model, 20 keys removed", zorder=5)
    a.set_xscale("log", base=2)
    a.set_xlim(2.0 ** 28, 2.0 ** 64.6)
    a.set_ylim(-0.03, 1.09)
    a.xaxis.set_major_locator(mt.FixedLocator([2.0 ** e for e in (28, 34, 40, 46, 52, 58, 64)]))
    a.xaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: "$2^{%d}$" % round(math.log2(v))))
    a.xaxis.set_minor_locator(mt.NullLocator())
    a.set_xlabel("Key value")
    a.set_ylabel("Position in the array (fraction)")
    a.grid(color="#E7EAEE", lw=0.5)
    a.set_axisbelow(True)
    for tip in (2.0 ** 49.6, 2.0 ** 61.6):
        a.annotate("", xy=(tip, 0.975), xytext=(2.0 ** 55.6, 0.84), arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6, shrinkA=0, shrinkB=0))
    a.text(2.0 ** 55.6, 0.82, "%d outlier keys" % len(big), fontsize=7, ha="center", va="top")
    a.text(2.0 ** 44.5, 0.535, "sends %.5f%% of the keys\nto a single leaf" % (100 * m["kept"]["fullest_leaf_share"]),
           fontsize=7, color=RUST, va="bottom", ha="center", linespacing=1.15)
    a.legend(loc="lower right", bbox_to_anchor=(1.0, 0.02), handlelength=2.2, borderaxespad=0.2, fontsize=6.6)
    a.set_title("(a) Root model of the RMI", loc="left", fontsize=7.5, fontweight="bold", color=NAVY)

    fb = fb_best()
    order = (("binary_search", "std::\nlower_bound"), ("pgm", "PGM-\nindex"), ("radixspline", "Radix-\nSpline"), ("rmi", "RMI"))
    for i, (idx, _) in enumerate(order):
        k, r = fb[("kept", idx)], fb[("removed", idx)]
        b.bar(i - 0.19, k, 0.36, color=NAVY, label="All keys" if i == 0 else None)
        b.bar(i + 0.19, r, 0.36, color=TEAL, label="20 keys removed" if i == 0 else None)
        b.text(i - 0.19, k + 14, "%.0f" % k, ha="center", fontsize=6.5)
        b.text(i + 0.19, r + 14, "%.0f" % r, ha="center", fontsize=6.5)
    b.set_xticks(range(len(order)))
    b.set_xticklabels([name for _, name in order])
    b.set_ylabel("Mean lookup latency (ns)")
    b.set_ylim(0, 1120)
    b.yaxis.grid(True, color="#E7EAEE", lw=0.5)
    b.set_axisbelow(True)
    b.tick_params(axis="x", length=0)
    b.legend(loc="upper right", borderaxespad=0.1, fontsize=6.6)
    b.set_title("(b) Latency of the best setting", loc="left", fontsize=7.5, fontweight="bold", color=NAVY)
    fig.tight_layout(w_pad=1.6, pad=0.4)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    style()
    approach(os.path.join(out, "approach_slide.png"))
    approach(os.path.join(out, "approach_report.png"), 6.5, 2.55)
    main_plot(os.path.join(out, "main_slide.png"))
    main_plot(os.path.join(out, "main_report.png"), 6.5, 2.3)
    fb_outliers(os.path.join(out, "fb_report.png"))
    architecture(os.path.join(out, "architecture_slide.png"))
    print("wrote 6 figures to", out)
