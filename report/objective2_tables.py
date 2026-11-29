"""Question 2 (memory against speed): tables for report/objective2_memory.md.

Reads the SOSD summary that wp12/scripts/summarize_wp12.py writes and prints every table in the
Objective 2 write-up, so each number there can be recomputed.

    python report/objective2_tables.py [report/figures/objective1/wp12_summary.csv]
"""
import csv
import sys
from collections import defaultdict

SRC = sys.argv[1] if len(sys.argv) > 1 else "report/figures/objective1/wp12_summary.csv"
LEARNED = ["rmi", "pgm", "radixspline"]
NONLEARNED = ["btree", "binary_search", "binary_search_branchless", "interpolation"]  # Eytzinger: 0.7 to 1.6 GB
NAMES = {"rmi": "RMI", "pgm": "PGM-index", "radixspline": "RadixSpline", "btree": "B+tree",
         "binary_search": "std::lower_bound", "binary_search_branchless": "branchless binary search",
         "interpolation": "interpolation search"}
DATASETS = ["books_200M_uint64", "fb_200M_uint64", "osm_cellids_200M_uint64", "wiki_ts_200M_uint64"]
SHORT = {d: d.split("_")[0] for d in DATASETS}
BUDGETS = [("100 KB", 100e3), ("1 MB", 1e6), ("10 MB", 10e6), ("100 MB", 100e6)]

rows = defaultdict(list)
with open(SRC, newline="") as f:
    for r in csv.DictReader(f):
        for k in ("bytes", "mean_ns", "p99_ns", "build_ms"):
            r[k] = float(r[k])
        rows[r["dataset"]].append(r)
assert set(DATASETS) <= set(rows), "missing datasets in " + SRC
for d in DATASETS:  # 6 sizes for the B+tree and RMI and RadixSpline, 5 for PGM
    n = defaultdict(int)
    for r in rows[d]:
        n[r["index"]] += 1
    assert (n["btree"], n["rmi"], n["pgm"], n["radixspline"]) == (6, 6, 5, 6), (d, dict(n))

mb = lambda b: f"{b / 1e6:.2f} MB" if b < 1e8 else f"{b / 1e6:.0f} MB"


def best(d, fams, limit):
    cand = [r for r in rows[d] if r["index"] in fams and r["bytes"] <= limit]
    return min(cand, key=lambda r: r["mean_ns"]) if cand else None


def label(r):
    if r["index"] == "btree":
        return f"B+tree every {r['config'].split('=')[1]}, {mb(r['bytes'])}"
    if r["bytes"] == 0:
        return NAMES[r["index"]]
    return f"{NAMES[r['index']]} {r['config'].replace(';', ', ')}, {mb(r['bytes'])}"


print("Table 2.1. Fastest index within each size budget: mean ns. Non-learned includes the 0-byte searches.")
print("| Dataset | Budget | Best non-learned | Best learned | Learned faster by |")
print("|---|---|---|---|---:|")
for d in DATASETS:
    for name, lim in BUDGETS:
        b, l = best(d, NONLEARNED, lim), best(d, LEARNED, lim)
        lt = f"{l['mean_ns']:.0f} ({label(l)})" if l else "none fits"
        sp = f"{b['mean_ns'] / l['mean_ns']:.2f}×" if l else "n/a"
        print(f"| {SHORT[d]} | {name} | {b['mean_ns']:.0f} ({label(b)}) | {lt} | {sp} |")

print("\nTable 2.2. Each family: fastest setting, and the largest setting against it.")
print("| Dataset | Index | Fastest setting: mean ns (size) | Largest setting: mean ns (size) | Largest vs fastest |")
print("|---|---|---|---|---:|")
for d in DATASETS:
    for fam in ["btree"] + LEARNED:
        fr = [r for r in rows[d] if r["index"] == fam]
        f_ = min(fr, key=lambda r: r["mean_ns"])
        big = max(fr, key=lambda r: r["bytes"])
        print(f"| {SHORT[d]} | {NAMES[fam]} | {f_['mean_ns']:.0f} ({f_['config']}, {mb(f_['bytes'])}) | "
              f"{big['mean_ns']:.0f} ({big['config']}, {mb(big['bytes'])}) | {big['mean_ns'] / f_['mean_ns']:.2f}× |")

print("\nTable 2.3. p99 (lookups timed one at a time) at the smallest and the largest setting of each learned family.")
print("| Dataset | Index | p99 smallest | p99 largest | Mean smallest | Mean largest |")
print("|---|---|---:|---:|---:|---:|")
for d in DATASETS:
    for fam in LEARNED:
        fr = sorted([r for r in rows[d] if r["index"] == fam], key=lambda r: r["bytes"])
        s, b = fr[0], fr[-1]
        print(f"| {SHORT[d]} | {NAMES[fam]} | {s['p99_ns']:.0f} | {b['p99_ns']:.0f} | {s['mean_ns']:.0f} | {b['mean_ns']:.0f} |")

print("\nTable 2.4. Build time range over the sweep (ms), smallest to largest setting.")
print("| Index | books | fb | osm | wiki |")
print("|---|---|---|---|---|")
for fam in ["btree"] + LEARNED:
    cells = []
    for d in DATASETS:
        fr = sorted([r for r in rows[d] if r["index"] == fam], key=lambda r: r["bytes"])
        cells.append(f"{fr[0]['build_ms']:,.0f} to {fr[-1]['build_ms']:,.0f}")
    print(f"| {NAMES[fam]} | " + " | ".join(cells) + " |")

print("\nCheck. Learned settings that a B+tree of the same or smaller size beats (dominated settings):")
for d in DATASETS:
    bt = [r for r in rows[d] if r["index"] == "btree"]
    for r in rows[d]:
        if r["index"] in LEARNED:
            worse = [b for b in bt if b["bytes"] <= r["bytes"] and b["mean_ns"] < r["mean_ns"]]
            if worse:
                print(f"  {SHORT[d]} {NAMES[r['index']]} {r['config']} ({mb(r['bytes'])}, {r['mean_ns']:.0f} ns) "
                      f"loses to B+tree every {min(worse, key=lambda b: b['bytes'])['config'].split('=')[1]} "
                      f"({mb(min(worse, key=lambda b: b['bytes'])['bytes'])}, {min(worse, key=lambda b: b['bytes'])['mean_ns']:.0f} ns)")
