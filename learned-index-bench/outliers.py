#!/usr/bin/env python3
"""Outlier test: read the CSVs of `bench --outliers=20` and print what the outlier keys cost and what the trimmed
root gets back (stdlib only).

  python outliers.py results/<cpu>_outliers.csv [more.csv ...] [--csv out.csv]

Per file, key distribution and key count it takes the fastest leaf count of each index and prints, in ns per lookup:
std::lower_bound, the Eytzinger layout, the RMI and the trimmed-root RMI, on the keys as generated and with the
outlier keys. The last columns are the ratios the report quotes. --csv also writes the rows to a file.
"""
import csv, os, sys


def best(rows, ds, n, idx):
    c = [float(r["median_ns"]) for r in rows if r["dataset"] == ds and r["n"] == n and r["index"] == idx]
    assert c, "no %s row for %s n=%s" % (idx, ds, n)
    return min(c)


def table(path):
    rows = list(csv.DictReader(open(path)))
    assert any(r["dataset"].endswith("+outliers") for r in rows), path + " is not from bench --outliers=K"
    out = []
    for dist in ("uniform", "lognormal"):
        for n in dict.fromkeys(r["n"] for r in rows if r["dataset"] == dist):
            clean = {i: best(rows, dist, n, i) for i in ("binary_search", "eytzinger", "rmi", "rmi_trim")}
            dirty = {i: best(rows, dist + "+outliers", n, i) for i in ("binary_search", "eytzinger", "rmi", "rmi_trim")}
            out.append({
                "file": os.path.basename(path), "keys": dist, "n": int(n),
                "std_ns": dirty["binary_search"], "eytzinger_ns": dirty["eytzinger"],
                "rmi_clean_ns": clean["rmi"], "rmi_trim_clean_ns": clean["rmi_trim"],
                "rmi_outliers_ns": dirty["rmi"], "rmi_trim_outliers_ns": dirty["rmi_trim"],
                "outliers_slow_rmi_by": dirty["rmi"] / clean["rmi"],
                "trim_speeds_rmi_by": dirty["rmi"] / dirty["rmi_trim"],
                "trim_vs_clean_rmi": dirty["rmi_trim"] / clean["rmi"],
                "trim_vs_eytzinger": dirty["eytzinger"] / dirty["rmi_trim"],
            })
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    dest = None
    if "--csv" in args:
        i = args.index("--csv"); dest = args[i + 1]; del args[i:i + 2]
    assert args, __doc__
    rows = [r for p in args for r in table(p)]
    for f in dict.fromkeys(r["file"] for r in rows):
        print("\n" + f)
        print("| Keys | n | std::lower_bound | Eytzinger | RMI, clean | RMI, outliers | Trimmed root, outliers | "
              "Outliers slow the RMI | Trim speeds it up | Trimmed vs Eytzinger |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        mine = [r for r in rows if r["file"] == f]
        for r in mine:
            print("| %s | %.0fM | %.0f | %.0f | %.0f | %.0f | %.0f | %.2f× | %.2f× | %.2f× |" % (
                r["keys"], r["n"] / 1e6, r["std_ns"], r["eytzinger_ns"], r["rmi_clean_ns"], r["rmi_outliers_ns"],
                r["rmi_trim_outliers_ns"], r["outliers_slow_rmi_by"], r["trim_speeds_rmi_by"], r["trim_vs_eytzinger"]))
        print("Trimmed root on the clean keys, against the plain RMI: " + ", ".join(
            "%s %.0fM %.0f vs %.0f ns" % (r["keys"], r["n"] / 1e6, r["rmi_trim_clean_ns"], r["rmi_clean_ns"]) for r in mine))
    if dest:
        with open(dest, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            for r in rows:
                w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
        print("\nwrote", dest)


if __name__ == "__main__":
    main()
