#!/usr/bin/env python3
"""How many of fb's outlier keys survive in the 50M subsample (every 4th key of fb_200M_uint64)?

Usage:  python fb_outliers_kept.py path/to/fb_200M_uint64

The report (Section 7) says that 20 keys above 2^40 break our linear-root RMI on fb, and that SOSD's tuned RMI
does not break on the 50M subsample. This check shows that the subsample still holds outliers, so the tuned
RMI was tested against them. The file is a count (uint64) followed by the sorted keys (uint64, little endian);
prep50.sh keeps keys 0, 4, 8, ... of it.
"""
import math, struct, sys

path = sys.argv[1]
with open(path, "rb") as f:
    n = struct.unpack("<Q", f.read(8))[0]
    tail_len = min(n, 4000)                      # the outliers are the largest keys, so they sit at the end
    f.seek(8 + 8 * (n - tail_len))
    tail = struct.unpack("<%dQ" % tail_len, f.read(8 * tail_len))
outliers = [(n - tail_len + i, k) for i, k in enumerate(tail) if k >= 2**40]
assert len(outliers) < tail_len, "more outliers than the tail read; raise tail_len"
kept = [(i, k) for i, k in outliers if i % 4 == 0]
print("keys in file: %d" % n)
print("keys >= 2^40: %d (one of them is 2^64 - 1, which our own driver drops)" % len(outliers))
print("kept by the every-4th-key subsample: %d, log2 = %s" % (len(kept), [round(math.log2(k), 1) for _, k in kept]))
