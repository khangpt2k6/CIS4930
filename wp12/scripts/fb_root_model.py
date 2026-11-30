#!/usr/bin/env python3
"""Why 20 keys break the RMI on fb: the root model with and without them.

  python wp12/scripts/fb_root_model.py <path>/fb_200M_uint64 [--out report/figures/objective1/fb_root_model.json]

Refits the RMI root exactly as wp12_bench.cpp does (least squares of leaf number on key, over all distinct keys
except 2^64 - 1) on fb as it is, and on fb without the keys at or above 2^40. For each case it records the line,
how many leaves receive a key and how many keys the fullest leaf receives. It also stores a thinned copy of the
key distribution for plotting. The file is read in chunks, so it needs little memory.
"""
import json, math, os, sys
import numpy as np

LEAVES = 1562499           # the "leaves=1562499" setting of the sweep (n / 128)
CUT = 1 << 40              # the ablation removes keys at or above this value
SENTINEL = (1 << 64) - 1   # dropped in every run (PGM-index reserves it)
CHUNK = 4_000_000


def chunks(mm):
    for s in range(0, len(mm), CHUNK):
        yield s, np.asarray(mm[s:s + CHUNK])


def analyse(mm, keep, n):
    """keep(chunk) -> boolean mask of the keys that are indexed. n = number of kept keys."""
    step = LEAVES / n
    # pass 1: means
    sx, i0 = [], 0
    for _, c in chunks(mm):
        k = c[keep(c)].astype(np.float64)
        sx.append(float(k.sum())); i0 += len(k)
    assert i0 == n
    mx = math.fsum(sx) / n
    my = step * (n - 1) / 2
    # pass 2: slope
    sxy, sxx, i0 = [], [], 0
    for _, c in chunks(mm):
        k = c[keep(c)].astype(np.float64)
        dx = k - mx
        dy = step * (i0 + np.arange(len(k), dtype=np.float64)) - my
        sxy.append(float((dx * dy).sum())); sxx.append(float((dx * dx).sum())); i0 += len(k)
    a = math.fsum(sxy) / math.fsum(sxx)
    b = my - a * mx
    # pass 3: which leaf each key goes to
    occ = np.zeros(LEAVES, dtype=np.int64)
    for _, c in chunks(mm):
        k = c[keep(c)].astype(np.float64)
        leaf = np.clip(np.floor(a * k + b), 0, LEAVES - 1).astype(np.int64)
        occ += np.bincount(leaf, minlength=LEAVES)
    top = np.sort(occ)[::-1]
    return {"n": int(n), "slope": a, "intercept": b, "leaves": LEAVES,
            "nonempty_leaves": int((occ > 0).sum()), "fullest_leaf_keys": int(top[0]),
            "fullest_leaf_share": float(top[0] / n), "second_leaf_keys": int(top[1])}


def main():
    path = sys.argv[1]
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "report/figures/objective1/fb_root_model.json"
    mm = np.memmap(path, dtype=np.uint64, mode="r", offset=8)
    count = int(np.fromfile(path, dtype=np.uint64, count=1)[0])
    assert count == len(mm), (count, len(mm))

    # the file is sorted; check it, count duplicates, and collect the large keys and a thinned sample
    n_all = n_cut = dup = 0
    prev = None
    big, sample_k, sample_i = [], [], []
    for s, c in chunks(mm):
        assert (c[1:] >= c[:-1]).all() and (prev is None or c[0] >= prev)
        dup += int((c[1:] == c[:-1]).sum()) + (1 if prev is not None and c[0] == prev else 0)
        prev = c[-1]
        m = c != SENTINEL
        n_all += int(m.sum()); n_cut += int((c < CUT).sum())
        big += [int(x) for x in c[(c >= CUT) & m]]
        idx = np.arange(0, len(c), 100_000)
        sample_k += [int(x) for x in c[idx]]; sample_i += [int(s + i) for i in idx]
    assert dup == 0, "fb has duplicate keys; the benchmark removes them first"

    res = {"file": os.path.basename(path), "cut": CUT, "keys_at_or_above_cut": big,
           "largest_key_below_cut": int(mm[n_cut - 1]), "smallest_key": int(mm[0]),
           "kept": analyse(mm, lambda c: c != SENTINEL, n_all),
           "removed": analyse(mm, lambda c: c < CUT, n_cut),
           "sample_keys": sample_k, "sample_ranks": sample_i}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(res, open(out, "w"), indent=1)
    for case in ("kept", "removed"):
        r = res[case]
        print(f"{case:8s} n={r['n']:,}  nonempty leaves={r['nonempty_leaves']:,} of {LEAVES:,}  "
              f"fullest leaf={r['fullest_leaf_keys']:,} keys ({100 * r['fullest_leaf_share']:.5f}%)")
    print(f"{len(big)} keys at or above 2^40; largest key below: 2^{math.log2(res['largest_key_below_cut']):.2f}")
    print("wrote", out)


if __name__ == "__main__":
    main()
