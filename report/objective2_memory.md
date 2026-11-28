# Objective 2: memory against speed

Question 2 of the proposal asks how much memory each index needs, and how its lookup latency changes as it is tuned larger or smaller. This write-up holds the full tables behind Section 5 ("At the same memory budget"), Table 4 and Figure 2 of the final report.

**Data and run.** Same run as Objective 1: `wp12/runs/20261127-171040-ryzen-win`, four 200M-key SOSD datasets, AMD Ryzen AI 7 350, Windows 11, pinned, median of 3 trials (see `wp12/README.md`). Size is the index alone, in bytes, not the sorted keys (1.6 GB, or 0.7 GB for wiki). Every number below is printed by `python report/objective2_tables.py`, which reads `report/figures/objective1/wp12_summary.csv`.

**What we swept.** The RMI over 6 leaf counts, the PGM-index over 5 values of ε, RadixSpline over 6 (radix bits, error) pairs, and the B+tree over 6 values of s (it indexes every s-th key and finishes with a binary search, as in SOSD). The proposal said we would vary the B+tree's node size. We vary s instead, as SOSD does, because s is what sets the size of SOSD's B+tree.

## Result 1: from 1 MB up, a learned index is the fastest option on every dataset

**Table 2.1. Fastest index within each size budget: mean ns. Non-learned options include the 0-byte searches.**

| Dataset | Budget | Best non-learned | Best learned | Learned faster by |
|---|---|---|---|---:|
| books | 100 KB | 762 (`std::lower_bound`) | 390 (PGM-index ε = 512, 0.02 MB) | 1.95× |
| books | 1 MB | 646 (B+tree every 8192, 0.42 MB) | 263 (RadixSpline 14 bits, error 256, 0.33 MB) | 2.45× |
| books | 10 MB | 519 (B+tree every 512, 6.65 MB) | 186 (RadixSpline 18 bits, error 64, 4.21 MB) | 2.79× |
| books | 100 MB | 494 (B+tree every 128, 26.61 MB) | 170 (RadixSpline 22 bits, error 16, 41.05 MB) | 2.91× |
| fb | 100 KB | 749 (`std::lower_bound`) | 563 (PGM-index ε = 2048, 0.09 MB) | 1.33× |
| fb | 1 MB | 647 (B+tree every 8192, 0.42 MB) | 430 (PGM-index ε = 512, 0.81 MB) | 1.50× |
| fb | 10 MB | 524 (B+tree every 512, 6.65 MB) | 360 (PGM-index ε = 128, 4.14 MB) | 1.46× |
| fb | 100 MB | 488 (B+tree every 128, 26.61 MB) | 327 (PGM-index ε = 32, 17.31 MB) | 1.49× |
| osm | 100 KB | 733 (`std::lower_bound`) | none fits | n/a |
| osm | 1 MB | 642 (B+tree every 8192, 0.42 MB) | 547 (RMI, 24,414 leaves, 0.59 MB) | 1.17× |
| osm | 10 MB | 515 (B+tree every 512, 6.65 MB) | 350 (RadixSpline 16 bits, error 128, 5.23 MB) | 1.47× |
| osm | 100 MB | 494 (B+tree every 128, 26.61 MB) | 264 (RadixSpline 22 bits, error 16, 56.59 MB) | 1.87× |
| wiki | 100 KB | 649 (`std::lower_bound`) | 351 (RMI, 2,759 leaves, 0.07 MB) | 1.85× |
| wiki | 1 MB | 533 (B+tree every 2048, 0.75 MB) | 195 (RadixSpline 16 bits, error 128, 0.42 MB) | 2.73× |
| wiki | 10 MB | 463 (B+tree every 512, 3.01 MB) | 131 (RadixSpline 20 bits, error 32, 4.40 MB) | 3.52× |
| wiki | 100 MB | 411 (B+tree every 32, 48.13 MB) | 121 (RadixSpline 22 bits, error 16, 16.50 MB) | 3.40× |

- The learned lead is largest on the smooth datasets (books and wiki, 1.9 to 3.5×) and smallest on osm, where nothing learned fits in 100 KB and the lead at 1 MB is only 1.17×.
- On fb the best learned index is always the PGM-index. Every one of the 12 RMI and RadixSpline settings is slower than a B+tree of the same or smaller size, or, for the smallest RMI (0.15 MB, 1,287 ns), slower than `std::lower_bound`. The cause is the 20 outlier keys discussed in Section 7 of the report: the PGM-index bounds the error of each segment, so outliers cannot spread to the rest of the keys.
- With no B+tree at all, a 24 KB PGM-index on books (ε = 512) is already 1.95× faster than `std::lower_bound`.

## Result 2: past a few tens of MB, more memory stops helping

**Table 2.2. Each family: its fastest setting, and its largest setting.**

| Dataset | Index | Fastest: mean ns (size) | Largest: mean ns (size) | Largest vs fastest |
|---|---|---|---|---:|
| books | B+tree | 491 (every 32, 106 MB) | 542 (every 8, 426 MB) | 1.10× |
| books | PGM-index | 251 (ε = 32, 4.21 MB) | 268 (ε = 8, 36.14 MB) | 1.07× |
| books | RadixSpline | 170 (22 bits, 41.05 MB) | 178 (24 bits, 142 MB) | 1.05× |
| fb | B+tree | 488 (every 32, 106 MB) | 555 (every 8, 426 MB) | 1.14× |
| fb | PGM-index | 327 (ε = 32, 17.31 MB) | 352 (ε = 8, 70.25 MB) | 1.08× |
| fb | RadixSpline | 547 (18 bits, 17.30 MB) | 661 (24 bits, 196 MB) | 1.21× |
| osm | B+tree | 485 (every 32, 106 MB) | 547 (every 8, 426 MB) | 1.13× |
| osm | PGM-index | 363 (ε = 32, 10.89 MB) | 384 (ε = 8, 45.90 MB) | 1.06× |
| wiki | B+tree | 411 (every 32, 48.13 MB) | 469 (every 8, 193 MB) | 1.14× |
| wiki | RadixSpline | 121 (22 bits, 16.50 MB) | 125 (24 bits, 64.09 MB) | 1.04× |

Rows where the largest setting is also the fastest are left out: the RMI on every dataset, RadixSpline on osm and the PGM-index on wiki.

- For the B+tree, the PGM-index and RadixSpline, the largest setting is 4 to 21% slower than a smaller one. Our reading is that the search window is already small at that point, so a larger index adds more memory traffic of its own than it saves. We did not read counters for these settings, so this is not a measured cause.
- The RMI is the exception. Its fastest setting is its largest (150 MB, or 68 MB on wiki). A likely reason is that one prediction reads a single 24-byte leaf, so a larger leaf table does not add steps to a lookup.
- On books, fb and wiki, the learned index within 10% of its best mean needs about 4 MB (books 4.21 MB, fb 4.14 MB, wiki 4.40 MB). On osm the best setting is 144 MB and the 11 MB RadixSpline is still 23% slower, so hard data needs more memory for the same speed.

## Result 3: memory buys the RMI's mean, not its tail

**Table 2.3. p99 of lookups timed one at a time, ns, at the smallest and largest setting of each learned family (mean for reference).**

| Dataset | Index | p99 smallest | p99 largest | Mean smallest | Mean largest |
|---|---|---:|---:|---:|---:|
| books | RMI | 1924 | 1874 | 300 | 205 |
| books | PGM-index | 1403 | 902 | 497 | 268 |
| books | RadixSpline | 1122 | 942 | 263 | 178 |
| fb | RMI | 3417 | 2224 | 1287 | 705 |
| fb | PGM-index | 1453 | 1052 | 563 | 352 |
| fb | RadixSpline | 1323 | 1643 | 603 | 661 |
| osm | RMI | 2204 | 1573 | 625 | 282 |
| osm | PGM-index | 1503 | 1012 | 625 | 384 |
| osm | RadixSpline | 1212 | 1192 | 413 | 253 |
| wiki | RMI | 1733 | 1503 | 351 | 126 |
| wiki | PGM-index | 1443 | 711 | 515 | 204 |
| wiki | RadixSpline | 1012 | 802 | 252 | 125 |

- On books, 1,000 times more memory (0.15 to 150 MB) cuts the RMI's mean by 31% (300 to 205 ns) but its p99 by only 3% (1,924 to 1,874 ns). The PGM-index cuts its p99 by 36% over its sweep. This matches the report's tail result: the RMI bounds its error only per leaf, and more leaves do not fix the few leaves with wide windows.
- On fb, a larger RadixSpline is slower in both mean and p99, again because of the outliers.

## Build time

**Table 2.4. Build time over the sweep, ms, smallest to largest setting.**

| Index | books | fb | osm | wiki |
|---|---|---|---|---|
| B+tree | 1 to 515 | 1 to 531 | 1 to 534 | 0 to 234 |
| RMI | 2,163 to 2,665 | 2,197 to 2,281 | 2,197 to 2,459 | 965 to 1,216 |
| PGM-index | 4,948 to 8,361 | 6,353 to 10,023 | 7,796 to 9,884 | 2,833 to 3,047 |
| RadixSpline | 1,743 to 3,023 | 1,880 to 3,163 | 2,158 to 3,394 | 941 to 1,053 |

Size changes the B+tree's build time by more than 500×, but the learned indexes' by at most 1.8×. Their build is dominated by one pass over the 200M keys, not by the size of the model. Section 8 of the report turns these build times into break-even lookups.

## Limitations

- One machine (the AMD laptop). The sizes where more memory stops helping (Result 2) may differ on other CPUs.
- Sizes count the index only. The Eytzinger layout is left out of the budgets because it is a full second copy of the keys (0.7 to 1.6 GB).
- Means are closed-loop and can overlap lookups. The p99 values come from lookups timed one at a time with a timer that ticks in 10 ns steps (report Section 4).
