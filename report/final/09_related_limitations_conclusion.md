## 9 Related work, limitations and conclusion

**Related work.**

- Kraska et al. [1] introduced learned indexes and the RMI, and reported average lookup times without tail latency or inserts. We rerun the RMI on 2026 laptops against tuned non-learned searches and an oracle, and report the p99 beside the mean.
- SOSD [7] made the comparison repeatable on real datasets, on one Intel Xeon Gold 6230 server, with average latency and multithreaded throughput. Its regression gave cache misses the most explanatory power and branch misses a negative coefficient. We reuse its datasets and B+tree, add tuned searches, an oracle and three laptop CPUs, and our counters show that in cache, branch misses do explain the RMI's lead over `std::lower_bound`.
- The PGM-index [4] and RadixSpline [5] give learned indexes with bounded error and fast builds. We use the authors' code unchanged and add what their papers do not report: a sweep at equal memory against a tuned B+tree, and fb's 20 outlier keys, which break RadixSpline but not the PGM-index.
- ALEX [6] makes a learned index updatable with gapped arrays. We test it where it should struggle, and a static PGM-index over a plain array scans 1,000 keys 1.7× faster.
- Wongkham et al. [9] evaluated updatable learned indexes on ten real datasets under changing data and concurrency. We test one updatable index single-threaded, but add a read-only comparison against tuned non-learned search on three CPUs, including ARM.
- Kornaropoulos et al. [10] showed that an attacker can poison a learned index by inserting crafted keys. We find a similar slowdown with no attacker: 20 natural outlier keys in fb make the RMI 3.2× slower.
- Khuong and Morin [2] showed how much a cache-friendly layout speeds up comparison-based search. We use their Eytzinger layout as our strongest non-learned baseline, and it beats every learned index on fb.

**Limitations.**

- **Run conditions.** The AMD runs had other applications open. In the SOSD run, another of our programs ran for a few minutes during the second trial (up to 1.9× slower on fb rows), and the laptop had switched to battery power by the end. The median of 3 trials still differs from each undisturbed trial by a median of 0.5% (at most 8%). The fb ablation ran on battery, so it is compared only within itself. The Intel run was pinned but on battery power, which can lower its clock, and its compiler was not recorded. The Apple laptop cannot pin threads. We therefore draw conclusions only from gaps of about 1.5× or more, or from ratios measured within one run.
- **One run per laptop** in the cross-CPU comparison, and counters on one CPU only, inside a virtual machine.
- **Timer limits.** The p99 values rely on a timer that ticks in 10 ns steps and costs 20 to 30 ns. They are reliable for lookups of hundreds of nanoseconds, not for in-cache lookups of a few tens.
- **Scope.** Single-threaded lookups of existing keys. No hash table at 200M keys, no full B+tree over every key (it would not fit in memory beside the keys), and only random inserts in question 3.
- **Sampled data.** The insert and scan experiments use 10M-key samples of books and osm.

**Conclusion.** We reached rung 4: on large, read-mostly data the best learned index beats the best tuned search by 1.2 to 1.9× on three of four datasets and a B+tree of equal size by 1.5 to 3.5×, because each lookup waits for fewer DRAM accesses, and its build pays off within 0.03 to 0.28 lookups per key. The lead disappears on fb's 20 outlier keys, in cache, under heavy inserts or long scans, and for small data on the Apple M6. The next team should try root models that resist outliers, lookups that depend on the previous one, multithreaded throughput, and counters on the Intel and Apple laptops.
