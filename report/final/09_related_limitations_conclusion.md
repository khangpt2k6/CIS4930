## 9 Related work, limitations and conclusion

**Related work.**

- Kraska et al. [1] introduced learned indexes and the RMI, with mean lookup times only (no tail latency or inserts). We rerun the RMI on 2026 laptops against tuned searches and an oracle, and add the p99.
- SOSD [7] made the comparison repeatable on real datasets, with mean latency and multithreaded throughput on one Xeon Gold 6230 server. Its regression ranked cache misses first and gave branch misses a negative coefficient. We reuse its datasets and B+tree, add tuned searches, an oracle and three laptop CPUs, and find that in cache, branch misses explain the RMI's lead over `std::lower_bound`.
- The PGM-index [4] and RadixSpline [5] give learned indexes with bounded error and fast builds. We use the authors' code unchanged and add what their papers do not report: a sweep at equal memory against a tuned B+tree, and fb's 20 outlier keys, which break RadixSpline but not the PGM-index.
- ALEX [6] makes a learned index updatable with gapped arrays. We test it where it should struggle, and a static PGM-index over a plain array scans 1,000 keys 1.7× faster.
- Wongkham et al. [9] tested updatable learned indexes on ten real datasets under changing data and concurrency. We test one, single-threaded, but add tuned baselines and three CPUs, including ARM.
- Kornaropoulos et al. [10] showed that an attacker can poison a learned index with crafted keys. We find a similar slowdown with no attacker: 20 natural outlier keys in fb make the RMI 3.2× slower.
- Khuong and Morin [2] showed how much a cache-friendly layout speeds up comparison-based search. Their Eytzinger layout is our strongest non-learned baseline, and it beats every learned index on fb.

**Limitations.**

- **Run conditions.** The AMD runs had other applications open. In the SOSD run, another of our programs ran briefly in trial 2 (up to 1.9× slower on fb rows), and the laptop was on battery by the end. The median of 3 trials still differs from each undisturbed trial by a median of 0.5% (at most 8%). The fb ablation ran on battery and is compared only within itself. The Intel run was pinned but on battery, which can lower its clock, and its compiler is unknown. The Apple laptop cannot pin threads. So we draw conclusions only from gaps of about 1.5× or more, or from ratios within one run.
- **One run per laptop** in the cross-CPU comparison, and counters on one CPU only, inside a VM.
- **Timer limits.** The p99 values rely on a timer that ticks in 10 ns steps and costs 20 to 30 ns. They are reliable for lookups of hundreds of nanoseconds, not for in-cache lookups of a few tens.
- **Scope.** Single-threaded lookups of existing keys. No hash table at 200M keys, no full B+tree over every key (it would not fit in memory beside the keys), and only random inserts in question 3.
- **Sampled data.** The insert and scan experiments use 10M-key samples of books and osm.

**Conclusion.** We reached rung 4: on large, read-mostly data the best learned index beats the best tuned search by 1.2 to 1.9× on three of four datasets and a B+tree of equal size by 1.5 to 3.5×, because each lookup waits for fewer DRAM accesses, and its build pays off within 0.03 to 0.28 lookups per key. The lead disappears on fb's 20 outlier keys, in cache, under heavy inserts or long scans, and for small data on the Apple M6. The next team should try root models that resist outliers, lookups that depend on the previous one, multithreaded throughput, and counters on the Intel and Apple laptops.
