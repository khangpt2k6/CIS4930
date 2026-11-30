#!/usr/bin/env python3
"""Vector figures for the paper (report/paper/main.tex), drawn from the summary files in report/figures/.

  python report/paper/make_figures.py            # writes report/paper/fig/*.pdf
  python report/paper/make_figures.py --png DIR  # also writes PNG previews to DIR

Inputs: objective1/wp12_summary.csv, objective1/wp12_fb_outliers.csv, objective1/fb_root_model.json
(from wp12/scripts/fb_root_model.py) and objective5/wp5_summary.csv. No number is typed in by hand.
Figures are 6.5 in wide, the text width of the paper, so the font sizes below are the printed sizes.
"""
import csv, json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "figures")
OUT = os.path.join(HERE, "fig")
PNG = sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None
W = 6.5

INK, MUTED, GRID, BAND = "#1a1a1a", "#555555", "#dddddd", "#f1f1f1"
BLUE, ORANGE, GREEN, PURPLE, RED = "#1f6fd0", "#e8622a", "#0a9a78", "#6a4ce2", "#c0392b"
DS = [("books_200M_uint64", "books"), ("fb_200M_uint64", "fb"), ("osm_cellids_200M_uint64", "osm"),
      ("wiki_ts_200M_uint64", "wiki")]
ROWS = [("binary_search", "std::lower_bound"), ("binary_search_branchless", "Branchless binary search"),
        ("interpolation", "Interpolation search"), ("eytzinger", "Eytzinger layout"), ("btree", "B+tree"),
        ("radixspline", "RadixSpline"), ("pgm", "PGM-index"), ("rmi", "RMI"), ("oracle", "Oracle")]
FAMILY = {"btree": ("B+tree", BLUE, "s"), "rmi": ("RMI", ORANGE, "o"), "pgm": ("PGM-index", GREEN, "^"),
          "radixspline": ("RadixSpline", PURPLE, "D")}
# last-level cache in bytes, as passed to compare_cpus.py in reproduce.sh
CPUS = [("AMD Ryzen AI 7 350 (x86)", "AMD Ryzen AI 7 350", RED, 16777216),
        ("Intel Core i7-1355U (x86)", "Intel Core i7-1355U", PURPLE, 12582912),
        ("Apple M6 (ARM)", "Apple M6", BLUE, 20971520)]


def style():
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "mathtext.fontset": "stix",
        "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
        "text.color": INK, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.minor.width": 0.4, "ytick.minor.width": 0.4, "pdf.fonttype": 42, "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02})


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, name + ".pdf"))
    if PNG:
        os.makedirs(PNG, exist_ok=True)
        fig.savefig(os.path.join(PNG, name + ".png"), dpi=200)
    plt.close(fig)
    print("wrote", name)


def sosd():
    rows = list(csv.DictReader(open(os.path.join(SRC, "objective1", "wp12_summary.csv"))))
    for r in rows:
        for k in ("bytes", "mean_ns", "p99_ns"):
            r[k] = float(r[k])
    return rows


def fig_best(rows):
    """Best setting of every index: closed-loop mean and isolated p99."""
    fig, axs = plt.subplots(1, 4, figsize=(W, 1.98), sharey=True)
    for ax, (ds, label) in zip(axs, DS):
        sub = [r for r in rows if r["dataset"] == ds]
        for y, (idx, _) in enumerate(ROWS):
            c = [r for r in sub if r["index"] == idx]
            if not c: continue
            b = min(c, key=lambda r: r["mean_ns"])
            ax.plot([b["mean_ns"], b["p99_ns"]], [y, y], color="#c9c9c9", lw=1.6, zorder=1, solid_capstyle="round")
            ax.scatter(b["mean_ns"], y, s=20, color=BLUE, zorder=3, edgecolor="white", linewidth=0.6)
            ax.scatter(b["p99_ns"], y, s=20, color=ORANGE, marker="D", zorder=3, edgecolor="white", linewidth=0.6)
        ax.axhspan(4.5, 7.5, color=BAND, zorder=0)
        ax.set_xscale("log"); ax.set_xlim(7, 6000)
        ax.xaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: "%g" % v))
        ax.xaxis.set_minor_formatter(mt.NullFormatter())
        ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
        ax.set_title(label, style="italic"); ax.set_xlabel("Latency (ns)")
        ax.tick_params(axis="y", length=0)
    axs[0].set_yticks(range(len(ROWS)), [n for _, n in ROWS])
    axs[0].invert_yaxis()
    h = [Line2D([], [], color=BLUE, marker="o", ls="", ms=5, label="Mean latency, lookups in a loop"),
         Line2D([], [], color=ORANGE, marker="D", ls="", ms=4.5, label="99th percentile, lookups timed one at a time")]
    fig.legend(handles=h, loc="lower center", ncol=2, bbox_to_anchor=(0.56, -0.07), columnspacing=2.5)
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig_best")


def fig_size(rows):
    """Mean latency against index size for every setting."""
    fig, axs = plt.subplots(1, 4, figsize=(W, 1.95), sharey=True)
    for ax, (ds, label) in zip(axs, DS):
        sub = [r for r in rows if r["dataset"] == ds]
        for idx, (name, color, mk) in FAMILY.items():
            c = sorted((r for r in sub if r["index"] == idx), key=lambda r: r["bytes"])
            ax.plot([r["bytes"] for r in c], [r["mean_ns"] for r in c], color=color, marker=mk, ms=3.6, lw=1.3,
                    label=name, markeredgecolor="white", markeredgewidth=0.5)
        bs = [r for r in sub if r["index"] == "binary_search"]
        ax.axhline(bs[0]["mean_ns"], color=MUTED, lw=0.9, ls="--", label="std::lower_bound (no index)")
        ey = [r for r in sub if r["index"] == "eytzinger"]
        ax.scatter(ey[0]["bytes"], ey[0]["mean_ns"], color=INK, marker="x", s=20, lw=1.1, zorder=4,
                   label="Eytzinger layout (copy of the keys)")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.xaxis.set_major_locator(mt.LogLocator(base=10, numticks=10))
        ax.xaxis.set_major_formatter(mt.FuncFormatter(
            lambda v, _: {1e5: "100 KB", 1e7: "10 MB", 1e9: "1 GB"}.get(v, "")))
        ax.xaxis.set_minor_formatter(mt.NullFormatter())
        ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: "%g" % v))
        ax.yaxis.set_minor_formatter(mt.FuncFormatter(lambda v, _: "%g" % v if v in (200, 300, 500) else ""))
        ax.grid(color=GRID, lw=0.5); ax.set_axisbelow(True)
        ax.set_title(label, style="italic"); ax.set_xlabel("Index size"); ax.set_ylim(95, 1500)
    axs[0].set_ylabel("Mean lookup latency (ns)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=6, bbox_to_anchor=(0.5, -0.09), columnspacing=1.4, handlelength=1.8)
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig_size")


def fig_cpus():
    """RMI speedup over binary search on the three laptops."""
    d = {}
    for r in csv.DictReader(open(os.path.join(SRC, "objective5", "wp5_summary.csv"))):
        d[(r["cpu"], r["dataset"], int(float(r["n"])))] = float(r["rmi_speedup"])
    names = {1e5: "100K", 1e6: "1M", 1e7: "10M", 1e8: "100M"}
    fig, axs = plt.subplots(1, 2, figsize=(W, 1.85), sharey=True)
    for ax, (ds, title) in zip(axs, [("uniform", "Uniform keys"), ("lognormal", "Lognormal keys")]):
        for key, label, color, llc in CPUS:
            x = sorted(n for (c, dd, n) in d if c == key and dd == ds)
            ax.axvline(llc / 8, color=color, lw=0.8, ls=":", alpha=0.9)
            ax.plot(x, [d[(key, ds, n)] for n in x], color=color, marker="o", ms=3.8, lw=1.5, label=label,
                    markeredgecolor="white", markeredgewidth=0.5)
        ax.axhline(1, color="#888888", lw=0.7)
        ax.set_xscale("log"); ax.xaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: names.get(v, "")))
        ax.xaxis.set_minor_formatter(mt.NullFormatter())
        ax.set_ylim(0, 9.6); ax.set_xlabel("Number of keys"); ax.set_title(title, style="italic")
        ax.grid(axis="y", color=GRID, lw=0.5); ax.set_axisbelow(True)
    axs[0].set_ylabel("RMI speedup over\nbinary search")
    axs[0].yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: "%g$\\times$" % v))
    h, l = axs[0].get_legend_handles_labels()
    h.append(Line2D([], [], color=MUTED, ls=":", lw=0.9)); l.append("Keys no longer fit in the last-level cache")
    fig.legend(h, l, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.09), columnspacing=1.6)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig_cpus")


def fig_fb():
    """fb: the RMI root with and without the 20 large keys, and what removing them does to latency."""
    m = json.load(open(os.path.join(SRC, "objective1", "fb_root_model.json")))
    L, n = m["kept"]["leaves"], m["kept"]["n"]
    ks, rk = m["sample_keys"], m["sample_ranks"]
    big = m["keys_at_or_above_cut"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 1.98), gridspec_kw={"width_ratios": [1.55, 1]})

    xs = [2.0 ** (e / 8) for e in range(28 * 8, 64 * 8 + 1)]
    line = lambda c: [min(1.0, max(0.0, (m[c]["slope"] * x + m[c]["intercept"]) / L)) for x in xs]
    xr = [x for x in xs if x <= m["largest_key_below_cut"] * 1.02]
    a.plot(ks, [r / n for r in rk], color=INK, lw=2.6, label="Keys of fb (true position)", zorder=3)
    a.scatter(big, [1.0] * len(big), s=13, color=INK, marker="o", zorder=4, clip_on=False)
    a.plot(xs, line("kept"), color=ORANGE, lw=1.6, label="Root model fitted to all keys", zorder=2)
    a.plot(xr, line("removed")[:len(xr)], color="#35e0b4", lw=1.1, ls=(0, (3, 2)),
           label="Root model, 20 keys removed", zorder=5)
    a.set_xscale("log", base=2); a.set_xlim(2.0 ** 28, 2.0 ** 64.6); a.set_ylim(-0.03, 1.09)
    a.xaxis.set_major_locator(mt.FixedLocator([2.0 ** e for e in (28, 34, 40, 46, 52, 58, 64)]))
    a.xaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: "$2^{%d}$" % round(__import__("math").log2(v))))
    a.xaxis.set_minor_locator(mt.NullLocator())
    a.set_xlabel("Key value"); a.set_ylabel("Position in the array (fraction)")
    a.grid(color=GRID, lw=0.5); a.set_axisbelow(True)
    for tip in (2.0 ** 49.6, 2.0 ** 61.6):
        a.annotate("", xy=(tip, 0.975), xytext=(2.0 ** 55.6, 0.84),
                   arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6, shrinkA=0, shrinkB=0))
    a.text(2.0 ** 55.6, 0.82, "%d outlier keys" % len(big), fontsize=7.5, ha="center", va="top")
    share = 100 * m["kept"]["fullest_leaf_share"]
    a.text(2.0 ** 44.5, 0.535, "sends %.5f%% of the keys\nto a single leaf" % share, fontsize=7.5, color=ORANGE,
           va="bottom", ha="center", linespacing=1.15)
    a.legend(loc="lower right", bbox_to_anchor=(1.0, 0.02), handlelength=2.2, borderaxespad=0.2)
    a.set_title("(a) Root model of the RMI", loc="left")

    rows = list(csv.DictReader(open(os.path.join(SRC, "objective1", "wp12_fb_outliers.csv"))))
    best = lambda cond, idx: min(float(r["mean_ns"]) for r in rows if r["condition"] == cond and r["index"] == idx)
    order = [("binary_search", "Binary\nsearch"), ("pgm", "PGM-\nindex"), ("radixspline", "Radix-\nSpline"), ("rmi", "RMI")]
    for i, (idx, _) in enumerate(order):
        k, r = best("kept", idx), best("removed", idx)
        b.bar(i - 0.19, k, 0.36, color=ORANGE, label="All keys" if i == 0 else None)
        b.bar(i + 0.19, r, 0.36, color=GREEN, label="20 keys removed" if i == 0 else None)
        b.text(i - 0.19, k + 14, "%.0f" % k, ha="center", fontsize=7)
        b.text(i + 0.19, r + 14, "%.0f" % r, ha="center", fontsize=7)
    b.set_xticks(range(len(order)), [n for _, n in order])
    b.set_ylabel("Mean lookup latency (ns)"); b.set_ylim(0, 1090)
    b.grid(axis="y", color=GRID, lw=0.5); b.set_axisbelow(True); b.tick_params(axis="x", length=0)
    b.legend(loc="upper right", ncol=1, borderaxespad=0.1)
    b.set_title("(b) Latency of the best setting", loc="left")
    fig.tight_layout(w_pad=1.6)
    save(fig, "fig_fb")


if __name__ == "__main__":
    style()
    rows = sosd()
    fig_best(rows); fig_size(rows); fig_cpus(); fig_fb()
