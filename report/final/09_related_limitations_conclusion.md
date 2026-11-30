## 9 Related work, limitations and conclusion

**Related work.**

- Kraska et al. [1] introduced learned indexes and the RMI, with mean lookup times only (no tail latency or inserts). We rerun the RMI on 2026 laptops against tuned searches and an oracle, and add the p99.
- SOSD [7] made the comparison repeatable on real datasets, with mean latency and multithreaded throughput on one Xeon Gold 6230 server. Its regression ranked cache misses first and gave branch misses a negative coefficient. We reuse its datasets and B+tree, add tuned searches, an oracle and three laptop CPUs, and find that in cache, branch misses explain the RMI's lead.
- The PGM-index [4] and RadixSpline [5] give learned indexes with bounded error and fast builds. We use the authors' code unchanged and add what their papers do not report: a sweep at equal memory against a tuned B+tree, and fb's 20 outlier keys, which break RadixSpline but not the PGM-index.
- ALEX [6] makes a learned index updatable with gapped arrays. We test it where it should struggle, and a static PGM-index over a plain array scans 1,000 keys 1.7× faster.
- Wongkham et al. [9] tested updatable learned indexes on ten real datasets under changing data and concurrency. We test one, single-threaded, but add tuned baselines and three CPUs, including ARM.
- Kornaropoulos et al. [10] showed that an attacker can poison a learned index with crafted keys. We find a similar slowdown with no attacker: 20 natural outlier keys in fb make the RMI 3.2× slower.
- Khuong and Morin [2] showed how much a cache-friendly layout speeds up comparison-based search. Their Eytzinger layout is our strongest non-learned baseline, and it beats every learned index on fb.

**Limitations.**

- **Run conditions.** The AMD runs had other applications open. In the SOSD run, another program ran briefly in trial 2 and the laptop was on battery by the end; the median of 3 trials differs from each undisturbed trial by at most 8%. The fb ablation ran on battery and is compared only within itself. The Intel runs are inside a Linux VM, where pinning fixes only a virtual CPU, and the Apple laptop cannot pin threads. So we draw conclusions only from gaps of about 1.5× or more, or from ratios within one run.
- **Two runs per laptop** in the cross-CPU comparison (RMI speedups agree within 13%, one in-cache AMD row within 28%), and counters on one CPU only, inside a VM.
- **Timer limits.** A 10 ns tick makes the p99 unreliable for in-cache lookups of a few tens of nanoseconds.
- **Scope.** Single-threaded lookups of existing keys. A hash table appears only in the 50M cross-check (one size per index, no tuned search), where it is fastest on three of four datasets but takes 2.1 GB and answers only exact matches. No B+tree over every key (it would not fit in memory). Question 3 uses random inserts and 10M-key samples only.

**Conclusion.** We reached rung 4: on large, read-mostly data the best learned index beats the best tuned search by 1.2 to 1.9× on three of four datasets and a B+tree of equal size by 1.5 to 3.5×, because each lookup waits for fewer DRAM accesses, and its build pays off within 0.03 to 0.28 lookups per key. The lead disappears on fb's 20 outlier keys, in cache, under heavy inserts or long scans, and on lognormal keys on the Apple M6. The next team should try outlier-resistant roots at equal memory, dependent lookups, multithreaded throughput, and counters on the Intel and Apple laptops.
