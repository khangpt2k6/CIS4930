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
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, Rectangle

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


def put_icon(ax, name, cx, cy, size, color, disc=None, zorder=7):
    """Draw an icon centered at (cx, cy), `size` inches wide, optionally on a soft disc."""
    limits = ax.get_xlim(), ax.get_ylim()
    if disc:
        ax.add_patch(Circle((cx, cy), size * 0.86, fc=disc, ec="none", zorder=zorder - 1))
    ax.imshow(icon_rgba(name, color), extent=(cx - size / 2, cx + size / 2, cy - size / 2, cy + size / 2),
              aspect="auto", interpolation="lanczos", zorder=zorder)
    ax.set_xlim(limits[0])
    ax.set_ylim(limits[1])


def _keys(t):
    """Position (0 to 1) of the key at t (0 to 1) for the drawing: two dense regions with a sparse one between."""
    s = lambda v: 1 / (1 + math.exp(-v))
    raw = lambda v: 0.50 * s((v - 0.22) * 24) + 0.50 * s((v - 0.78) * 24) + 0.15 * v
    return (raw(t) - raw(0)) / (raw(1) - raw(0))


KNOTS = (0.0, 0.36, 0.64, 1.0)   # the model: straight pieces between these keys


def _model(t):
    for a, b in zip(KNOTS, KNOTS[1:]):
        if a <= t <= b:
            return _keys(a) + (_keys(b) - _keys(a)) * (t - a) / (b - a)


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
             ("window", "window p ± ε", "ε = error bound", "#E9F4F2", TEAL, INK, TEAL),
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

    # the plot: key value across, position in the sorted array up. The array itself stands along the position axis.
    sx, sw = 0.30, 0.12
    x0, x1, y0, y1 = sx + sw + 0.06, w - 0.34, 0.36, by - 0.40
    P = lambda t, v: (x0 + t * (x1 - x0), y0 + v * (y1 - y0))
    ax.plot([x0, x1 + 0.04], [y0, y0], color=GRAY, lw=0.8)

    seed, ts = 11, []
    for i in range(46):
        seed = (seed * 1664525 + 1013904223) % 4294967296
        ts.append((i + 0.3 + 0.4 * seed / 4294967296) / 46)
    eps = max(abs(_keys(t) - _model(t)) for t in ts)          # the largest error over all keys
    q = min((t for t in ts if 0.80 < t < 0.93), key=lambda t: abs((_keys(t) - _model(t)) - 0.76 * eps))   # query key
    p_pred, p_true = _model(q), _keys(q)

    # the band p ± eps around the model, the model, and the keys
    grid = [i / 200 for i in range(201)]
    up = [P(t, min(1.0, _model(t) + eps)) for t in grid]
    lo = [P(t, max(0.0, _model(t) - eps)) for t in reversed(grid)]
    ax.add_patch(Polygon(up + lo, closed=True, fc=TEALSOFT, ec="none", alpha=0.55, zorder=1))
    for a, b in zip(KNOTS, KNOTS[1:]):
        (ax_, ay_), (bx_, by_) = P(a, _model(a)), P(b, _model(b))
        ax.plot([ax_, bx_], [ay_, by_], color=TEAL, lw=1.9, solid_capstyle="round", zorder=3)
    for k in KNOTS[1:-1]:
        ax.add_patch(Circle(P(k, _model(k)), 0.028, fc="white", ec=TEAL, lw=0.9, zorder=4))
    ax.scatter([P(t, _keys(t))[0] for t in ts], [P(t, _keys(t))[1] for t in ts], s=5.5, color=GRAY, zorder=5, linewidths=0)

    # one lookup: query key -> model -> predicted position p -> window in the array -> true position
    kx, py = P(q, p_pred)
    ty = P(q, p_true)[1]
    dash = dict(color=RUST, lw=0.9, ls=(0, (3, 2)), zorder=6)
    ax.plot([kx, kx], [y0, py], **dash)
    ax.annotate("", xy=(sx + sw + 0.012, py), xytext=(kx, py),
                arrowprops=dict(arrowstyle="-|>", color=RUST, lw=0.9, ls=(0, (3, 2)), shrinkA=0, shrinkB=0, mutation_scale=7), zorder=6)
    ax.add_patch(Circle((kx, py), 0.034, fc=RUST, ec="white", lw=0.7, zorder=8))
    ax.add_patch(Circle((kx, ty), 0.034, fc=NAVY, ec="white", lw=0.7, zorder=8))
    ax.plot([kx, kx], [y0 - 0.03, y0 + 0.03], color=RUST, lw=1.2, zorder=6)
    ax.text(kx, y0 - 0.06, "query key", fontsize=7, color=RUST, fontweight="bold", ha="center", va="top")
    ax.text(x0 + 0.08, py + 0.035, "predicted position p", fontsize=7, color=RUST, fontweight="bold", va="bottom")
    ax.text(kx - 0.07, ty + 0.015, "true position", fontsize=7, color=NAVY, fontweight="bold", ha="right", va="bottom")
    ax.text(P(0.45, 0)[0], y0 - 0.06, "key value", fontsize=6.6, color=GRAY, ha="center", va="top")
    lx, ly = P(0.385, 0)[0], y0 + min(0.30, 0.25 * (y1 - y0))                      # a two-line legend in the empty corner under the model
    ax.plot([lx, lx + 0.17], [ly, ly], color=TEAL, lw=1.9, solid_capstyle="round")
    ax.text(lx + 0.23, ly, "model f(key), in linear pieces", fontsize=6.6, color=TEAL, fontweight="bold", va="center")
    ax.add_patch(Rectangle((lx, ly - 0.165), 0.17, 0.07, fc=TEALSOFT, ec="none", alpha=0.75))
    ax.text(lx + 0.23, ly - 0.13, "± ε band: holds every key", fontsize=6.6, color=TEAL, va="center")

    # the sorted array along the position axis: only the cells within p ± eps are searched
    n = 20
    g = 0.012
    ch = (y1 - y0 - (n - 1) * g) / n
    cell_of = lambda v: min(n - 1, max(0, int(v * n)))
    lo_c, hi_c = cell_of(p_pred - eps), cell_of(p_pred + eps)
    for i in range(n):
        fill, edge = ("white", RULE)
        if lo_c <= i <= hi_c:
            fill = edge = TEALSOFT
        if i == cell_of(p_pred):
            edge = RUST
        if i == cell_of(p_true):
            fill = edge = NAVY
        ax.add_patch(Rectangle((sx, y0 + i * (ch + g)), sw, ch, fc=fill, ec=edge, lw=0.5, zorder=2))
    wy0, wy1 = y0 + lo_c * (ch + g), y0 + hi_c * (ch + g) + ch
    ax.plot([sx - 0.045, sx - 0.045], [wy0, wy1], color=TEAL, lw=1.1, solid_capstyle="butt")
    for yy in (wy0, wy1):
        ax.plot([sx - 0.045, sx - 0.015], [yy, yy], color=TEAL, lw=1.1)
    ax.text(sx - 0.085, (wy0 + wy1) / 2, "search p ± ε", fontsize=6.6, color=TEAL, fontweight="bold", rotation=90,
            ha="right", va="center")
    ax.text(sx + sw / 2, y1 + 0.045, "position", fontsize=6.6, color=GRAY, ha="center", va="bottom")
    ax.text(sx - 0.03, y0 - 0.06, "sorted array", fontsize=6.6, color=GRAY, ha="left", va="top")
    fig.savefig(path)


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
    print("wrote 5 figures to", out)
