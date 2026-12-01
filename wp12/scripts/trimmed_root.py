#!/usr/bin/env python3
"""Trimmed-root RMI on the SOSD datasets (report Section 7): what the root fitted without 0.1% of the keys at each end
gets back on fb, and whether it costs anything on the other datasets (stdlib only).

  python wp12/scripts/trimmed_root.py [--csv out.csv] trial.csv [trial.csv ...]

Every argument is one trial CSV of wp12_bench that was run with rmi_robust in --only. A trial may hold only some of the
datasets or indexes (the Dec 1 run was interrupted in its second trial), so every number is printed with the number of
trials behind it. Ratios are taken inside one trial, between rows that were timed minutes apart, and the table lists
the lowest and the highest of them next to the median latency.
"""
import csv, statistics as st, sys

DS = {"books_200M_uint64": "books", "fb_200M_uint64": "fb", "osm_cellids_200M_uint64": "osm", "wiki_ts_200M_uint64": "wiki"}
IDX = ["binary_search", "eytzinger", "pgm", "radixspline", "rmi", "rmi_robust"]
NAMES = {"binary_search": "std::lower_bound", "eytzinger": "Eytzinger", "pgm": "PGM-index", "radixspline": "RadixSpline",
         "rmi": "RMI", "rmi_robust": "RMI, trimmed root"}


def best(rows, ds, idx):
    """Fastest setting of one index on one dataset in one trial: (mean ns, config, MB), or None."""
    c = [(float(r["mean_ns"]), r["config"], int(r["bytes"]) / 1e6) for r in rows if r["dataset"] == ds and r["index"] == idx]
    return min(c) if c else None


def span(v, fmt="%.0f"):
    lo, hi = fmt % min(v), fmt % max(v)
    return lo if lo == hi else "%s to %s" % (lo, hi)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    dest = None
    if "--csv" in args:
        i = args.index("--csv"); dest = args[i + 1]; del args[i:i + 2]
    assert args, __doc__
    trials = []
    for p in args:
        rows = list(csv.DictReader(open(p)))
        assert all(r["checked"] == "2000000" for r in rows), p + ": a row was not verified on all 2M queries"
        trials.append(rows)
    out = []
    print("| Dataset | Index | Trials | Mean ns: median (lowest to highest) | Fastest setting | Trimmed root is faster by |")
    print("|---|---|---:|---|---|---|")
    for ds, name in DS.items():
        have = [t for t in trials if best(t, ds, "rmi_robust") and best(t, ds, "rmi")]
        if not have:
            continue
        for idx in IDX:
            b = [(best(t, ds, idx), best(t, ds, "rmi_robust")) for t in have if best(t, ds, idx)]
            if not b:
                continue
            ns = [x[0][0] for x in b]
            ratio = [x[0][0] / x[1][0] for x in b]
            # the fastest setting can differ between trials: list each one once, with its size
            cfg = " or ".join(dict.fromkeys("%s (%.0f MB)" % (x[0][1], x[0][2]) for x in b))
            out.append({"dataset": name, "index": idx, "trials": len(b), "median_ns": round(st.median(ns), 1),
                        "min_ns": round(min(ns), 1), "max_ns": round(max(ns), 1), "fastest_setting": cfg,
                        "trimmed_faster_min": round(min(ratio), 2), "trimmed_faster_max": round(max(ratio), 2)})
            print("| %s | %s | %d | %.0f (%s) | %s | %s |" % (
                name, NAMES[idx], len(b), st.median(ns), span(ns), cfg,
                "" if idx == "rmi_robust" else span(ratio, "%.2f") + "×"))
    # The same RMI at each size on fb: the trimmed root against the unchanged one, per leaf count.
    print("\nfb, RMI at each size: trimmed root / unchanged root, mean ns (median over the trials that have the row)")
    fb = "fb_200M_uint64"
    for cfg in dict.fromkeys(r["config"] for t in trials for r in t if r["dataset"] == fb and r["index"] == "rmi_robust"):
        get = lambda idx: [float(r["mean_ns"]) for t in trials for r in t
                           if r["dataset"] == fb and r["index"] == idx and r["config"] == cfg]
        mb = next(int(r["bytes"]) / 1e6 for t in trials for r in t
                  if r["dataset"] == fb and r["index"] == "rmi_robust" and r["config"] == cfg)
        print("  %-16s %6.1f MB  %4.0f / %4.0f ns" % (cfg, mb, st.median(get("rmi_robust")), st.median(get("rmi"))))
    if dest:
        with open(dest, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0]))
            w.writeheader(); w.writerows(out)
        print("\nwrote", dest)


if __name__ == "__main__":
    main()
