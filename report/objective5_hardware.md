# Objective 5: Do learned indexes win on every CPU?

*Every number comes from `learned-index-bench/results/*.csv`, summarized by `learned-index-bench/compare_cpus.py` into `report/figures/objective5/wp5_summary.csv`, `wp5_tuned.csv` and `wp5_power.csv`. Three CPUs: two x86 (AMD, Intel) and one ARM (Apple).*

## 5.1 Method

Every teammate runs the same benchmark, `learned-index-bench/bench.cpp`, on their own laptop. It compares a two-stage linear RMI (Kraska et al.) with plain binary search over sorted 64-bit keys.

- **Datasets.** Uniform and lognormal(0, 2) keys at five sizes, from 100K to 100M keys.
  - The keys are generated in the benchmark from a fixed seed and de-duplicated.
  - The key counts match across machines to within 2 keys (out of up to 100M).
- **Measurement.** Each result is the median of 5 runs, after 1 warm-up run. Each run is 2M random lookups of existing keys.
- **RMI settings.** The RMI is tried at 4 leaf counts. We report the fastest per size. The same four leaf counts are used on every laptop.
- **Two runs per laptop.** The main run gives Table 5.1. A second run with `--baselines` adds the tuned non-learned searches and the oracle (Section 5.4), and shows how well the main run repeats (Section 5.6).
- **Power.** The Intel and Apple laptops were first run on battery (Nov 25). Both were rerun on AC power on Nov 29, and the AC runs are the main runs here. Section 5.5 compares the two.

| | AMD Ryzen AI 7 350 | Intel Core i7-1355U | Apple M6 |
|---|---|---|---|
| Architecture | x86-64 | x86-64 (2 P-cores, 8 E-cores) | ARM64 |
| Last-level cache | 16 MB L3 | 12 MB L3 (Intel specification) | 20 MB L2 per CPU cluster (`sysctl`) |
| Operating system | Windows 11 | Ubuntu 26.04 under WSL2, on Windows 11 | macOS 27.2.1 |
| Compiler and flags | MinGW g++ 16.1, `-O3 -march=native` | g++ 15.2, `-O3 -march=native` | Apple clang 17, `-O3 -mcpu=native` |
| Thread pinning | pinned (`--pin`) | pinned to virtual CPU 0 of the VM | not possible on macOS |
| Power | AC | AC, Balanced power plan | AC, Low Power Mode off |
| Machine file (in `learned-index-bench/results/`) | `ryzen_ai7_350_x86_baselines_machine.txt` | `intel_i7_1355u_x86_ac_machine.txt` | `apple_m6_arm_ac_machine.txt` |

The Ryzen column describes its second run (Nov 27). Its main run (Oct 27) was pinned, but its compiler and power source were not recorded.

The 8-byte keys alone fill the last-level cache at about 1.6M keys on the Intel, 2.1M keys on the Ryzen and 2.6M keys on the M6. The dotted lines in the figures mark these points.

## 5.2 Results

**Table 5.1. Median lookup latency in ns, main run of each laptop. "RMI" is the fastest of 4 leaf counts. Speedup = binary search ÷ RMI.**

| Keys | Binary search: Ryzen | Intel | M6 | RMI: Ryzen | Intel | M6 | Speedup: Ryzen | Intel | M6 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uniform 100K | 103.4 | 113.3 | 24.2 | 31.7 | 33.6 | 9.4 | 3.3× | 3.4× | 2.6× |
| uniform 1M | 158.6 | 188.2 | 30.6 | 41.9 | 42.3 | 10.5 | 3.8× | 4.4× | 2.9× |
| uniform 10M | 320.1 | 546.0 | 97.1 | 56.3 | 69.7 | 19.6 | 5.7× | 7.8× | 5.0× |
| uniform 50M | 458.8 | 802.9 | 210.1 | 72.2 | 105.0 | 29.3 | 6.4× | 7.6× | 7.2× |
| uniform 100M | 525.5 | 914.6 | 280.1 | 81.1 | 120.7 | 31.1 | 6.5× | 7.6× | 9.0× |
| lognormal 100K | 99.9 | 107.4 | 24.1 | 70.2 | 75.3 | 25.2 | 1.4× | 1.4× | **0.96×** |
| lognormal 1M | 156.0 | 181.3 | 31.2 | 88.0 | 93.2 | 32.4 | 1.8× | 1.9× | **0.96×** |
| lognormal 10M | 314.4 | 564.2 | 92.7 | 119.7 | 156.3 | 50.7 | 2.6× | 3.6× | 1.8× |
| lognormal 50M | 449.1 | 778.9 | 210.7 | 130.8 | 149.5 | 69.5 | 3.4× | 5.2× | 3.0× |
| lognormal 100M | 514.8 | 901.0 | 282.7 | 131.8 | 170.0 | 74.9 | 3.9× | 5.3× | 3.8× |

![Figure 5.1](figures/objective5/fig5_1_latency_vs_keys.png)

**Figure 5.1.** Lookup latency against key count on each CPU, log-log. Dashed lines are binary search; solid lines are the fastest RMI setting. Dotted vertical lines mark where the keys exceed each CPU's last-level cache.

![Figure 5.2](figures/objective5/fig5_2_rmi_speedup.png)

**Figure 5.2.** RMI speedup over binary search on each CPU. Above 1, the learned index is faster.

## 5.3 Findings

1. **The M6 is the fastest CPU for both methods, by most when the data fits in cache.**
   - For binary search, the M6 is 4.1 to 5.2× faster than the Ryzen up to 1M keys. At 100M keys it is only 1.8 to 1.9× faster.
   - For the RMI, the M6 is 2.7 to 4.0× faster than the Ryzen up to 1M keys, and 1.8 to 2.6× faster at 100M.
   - The gap shrinks once lookups have to go to main memory. This fits main-memory latency, not core speed, setting the cost at large sizes; we did not measure memory latency directly (Objective 3).
2. **On all three CPUs, the learned index wins more as the data grows.**
   - The RMI's speedup over binary search climbs past the cache limit on every machine.
   - Uniform keys: the speedup rises from 3.3× to 6.5× on the Ryzen, from 3.4× to 7.6× on the Intel, and from 2.6× to 9.0× on the M6.
   - Lognormal keys: it rises from 1.4× to 3.9× on the Ryzen, from 1.4× to 5.3× on the Intel, and from 0.96× to 3.8× on the M6.
   - This matches the project's premise: a learned model saves the most when each binary-search step is a cache miss.
3. **The Intel gains more than the Ryzen, because main memory costs its binary search more.**
   - In cache (up to 1M keys), the Intel is only 1.1 to 1.2× slower than the Ryzen for binary search, and within 7% for the RMI.
   - From 10M keys on, its binary search is 1.7 to 1.8× slower than the Ryzen's, while its RMI is only 1.1 to 1.5× slower.
   - So the Intel's speedup is above the Ryzen's at every size from 1M keys: 7.6× against 6.5× on uniform keys at 100M, and 5.3× against 3.9× on lognormal keys.
   - The RMI needs fewer dependent memory accesses per lookup (Objective 3), so it loses less when each access is slow. We have no counter data from the Intel to confirm this.
4. **Whether the learned index wins at small sizes depends on the CPU.**
   - With lognormal keys at 100K and 1M, the RMI is 4% slower than binary search on the M6 (25.2 vs 24.1 ns and 32.4 vs 31.2 ns), in both runs. On both x86 laptops it is still 1.4 to 1.9× faster.
   - Here the RMI's model is inaccurate: its last-mile search window averages 2^7 to 2^9 keys (the `avg_log2_err` column). Meanwhile, binary search over cache-resident keys is very fast on the M6.
   - So a hardware change alone can turn a learned-index win into a loss. "Learned indexes beat binary search" holds on these laptops only once the keys exceed the cache, or when the model is accurate (uniform keys).
5. **On uniform keys at large sizes, the learned index benefits more from the M6 than binary search does.**
   - At 100M uniform keys, the RMI is 2.6× faster on the M6 than on the Ryzen, while binary search is only 1.9× faster. So the RMI's speedup over binary search is higher on the M6 (9.0× vs 6.5×; 8.5× vs 6.4× in the second runs).
   - On lognormal keys there is no such effect: both are 1.8× faster on the M6, and the speedups match (3.8× vs 3.9×).
   - One explanation is that an accurate RMI makes few, independent memory accesses, which a wide out-of-order core can overlap. We have no counter data from the M6 to confirm this.

## 5.4 Against the best tuned search on each CPU

Binary search is the default, not the best non-learned search. The second run of each laptop adds a branchless binary search, the Eytzinger layout with prefetching and interpolation search (Objective 1 describes them).

**Table 5.2. Second run of each laptop: the fastest tuned non-learned search and its latency in ns, the RMI in the same run, and RMI speedup over that search. Below 1 (bold), the tuned search wins. The last columns give the RMI's speedup over binary search in the main run and in the second run.**

| Keys | Best tuned search: Ryzen | Intel | M6 | RMI: Ryzen | Intel | M6 | RMI over best tuned: Ryzen | Intel | M6 | Over binary search, main / second: Ryzen | Intel | M6 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uniform 100K | branchless 29.4 | branchless 26.6 | branchless 9.3 | 41.2 | 33.1 | 9.4 | **0.71×** | **0.80×** | **0.98×** | 3.3 / 2.3 | 3.4 / 3.2 | 2.6 / 2.6 |
| uniform 1M | Eytzinger 51.2 | Eytzinger 51.4 | Eytzinger 13.6 | 58.2 | 41.7 | 10.3 | **0.88×** | 1.2× | 1.3× | 3.8 / 3.6 | 4.4 / 4.4 | 2.9 / 3.0 |
| uniform 10M | Eytzinger 133.7 | Eytzinger 150.7 | Eytzinger 40.6 | 71.4 | 80.6 | 19.6 | 1.9× | 1.9× | 2.1× | 5.7 / 6.0 | 7.8 / 7.3 | 5.0 / 4.8 |
| uniform 50M | Eytzinger 234.7 | Eytzinger 269.5 | Eytzinger 66.0 | 97.5 | 95.3 | 29.4 | 2.4× | 2.8× | 2.2× | 6.4 / 5.9 | 7.6 / 8.7 | 7.2 / 7.1 |
| uniform 100M | interpolation 252.0 | interpolation 337.5 | Eytzinger 73.7 | 102.6 | 121.8 | 32.0 | 2.5× | 2.8× | 2.3× | 6.5 / 6.4 | 7.6 / 8.0 | 9.0 / 8.5 |
| lognormal 100K | branchless 26.1 | branchless 27.5 | branchless 9.2 | 93.3 | 73.3 | 25.2 | **0.28×** | **0.38×** | **0.36×** | 1.4 / 1.4 | 1.4 / 1.5 | 0.96 / 0.96 |
| lognormal 1M | Eytzinger 54.3 | Eytzinger 47.3 | Eytzinger 14.0 | 120.4 | 90.8 | 32.4 | **0.45×** | **0.52×** | **0.43×** | 1.8 / 1.7 | 1.9 / 2.0 | 0.96 / 0.97 |
| lognormal 10M | Eytzinger 130.6 | Eytzinger 152.8 | Eytzinger 43.2 | 147.0 | 157.4 | 52.4 | **0.89×** | **0.97×** | **0.82×** | 2.6 / 2.7 | 3.6 / 3.6 | 1.8 / 1.8 |
| lognormal 50M | Eytzinger 210.6 | Eytzinger 253.0 | Eytzinger 66.5 | 158.5 | 168.4 | 68.5 | 1.3× | 1.5× | **0.97×** | 3.4 / 3.5 | 5.2 / 4.7 | 3.0 / 3.0 |
| lognormal 100M | Eytzinger 237.5 | Eytzinger 396.6 | Eytzinger 75.3 | 161.2 | 176.1 | 72.6 | 1.5× | 2.3× | 1.04× | 3.9 / 3.9 | 5.3 / 5.5 | 3.8 / 3.9 |

1. **The same tuned search wins on every CPU.** It is the branchless search at 100K keys and the Eytzinger layout from 1M keys. At 100M uniform keys, interpolation search passes the Eytzinger layout on the two x86 laptops.
2. **In cache, a tuned search beats the RMI on all three CPUs.** At 100K keys the RMI reaches 0.71 to 0.98× of the branchless search on uniform keys, and 0.28 to 0.38× on lognormal keys. On lognormal keys the tuned search still wins at 10M keys on all three (0.82 to 0.97×).
3. **Out of cache on uniform keys, the RMI wins on all three CPUs by a similar factor.** From 10M keys it is 1.9 to 2.8× faster than the best tuned search. That is about a third of its 5 to 9× lead over binary search.
4. **On lognormal keys the win does not transfer to the M6.** At 100M keys the RMI beats the best tuned search by 2.3× on the Intel and 1.5× on the Ryzen. On the M6 the two tie (1.04×), and at 50M keys the Eytzinger layout is ahead (0.97×). So on the M6, with these keys, the RMI never clearly beats the best tuned search at any size. We have no counter data from the M6 to explain it.

## 5.5 Battery against AC power

**Table 5.3. The earlier battery run against the AC rerun: binary search latency in ns, how much slower the battery run was for binary search and for the RMI, and the RMI speedup in each run.**

| Keys | Intel binary search: battery | AC | Binary search slower by | RMI slower by | Speedup: battery / AC | M6 binary search: battery | AC | Binary search slower by | RMI slower by | Speedup: battery / AC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uniform 100K | 119.2 | 113.3 | 1.05× | 1.18× | 3.0× / 3.4× | 25.5 | 24.2 | 1.05× | 1.08× | 2.5× / 2.6× |
| uniform 1M | 214.9 | 188.2 | 1.14× | 1.15× | 4.4× / 4.4× | 37.4 | 30.6 | 1.22× | 1.02× | 3.5× / 2.9× |
| uniform 10M | 1,019.5 | 546.0 | 1.87× | 1.55× | 9.4× / 7.8× | 134.9 | 97.1 | 1.39× | 1.22× | 5.7× / 5.0× |
| uniform 50M | 1,363.1 | 802.9 | 1.70× | 1.67× | 7.8× / 7.6× | 254.8 | 210.1 | 1.21× | 1.09× | 8.0× / 7.2× |
| uniform 100M | 1,691.8 | 914.6 | 1.85× | 1.50× | 9.4× / 7.6× | 290.8 | 280.1 | 1.04× | 1.09× | 8.6× / 9.0× |
| lognormal 100K | 121.1 | 107.4 | 1.13× | 1.15× | 1.4× / 1.4× | 24.7 | 24.1 | 1.02× | 1.03× | 0.95× / 0.96× |
| lognormal 1M | 232.1 | 181.3 | 1.28× | 1.19× | 2.1× / 1.9× | 30.9 | 31.2 | 0.99× | 1.00× | 0.95× / 0.96× |
| lognormal 10M | 955.3 | 564.2 | 1.69× | 1.24× | 4.9× / 3.6× | 97.2 | 92.7 | 1.05× | 1.03× | 1.9× / 1.8× |
| lognormal 50M | 1,283.2 | 778.9 | 1.65× | 1.69× | 5.1× / 5.2× | 218.7 | 210.7 | 1.04× | 1.03× | 3.1× / 3.0× |
| lognormal 100M | 1,642.4 | 901.0 | 1.82× | 1.64× | 5.9× / 5.3× | 303.8 | 282.7 | 1.07× | 1.00× | 4.0× / 3.8× |

1. **On the Intel, the battery run was 1.2 to 1.9× slower once the keys left the cache.** In cache it was 1.05 to 1.28× slower. From 10M keys, binary search was 1.65 to 1.87× slower and the RMI 1.24 to 1.69× slower.
2. **The battery run overstated the Intel's lead.** Binary search slowed down more than the RMI, so the battery run gave a speedup of 9.4× at 100M uniform keys, against 7.6× on AC. It also made the Intel look 3.2× slower than the Ryzen for binary search at 100M keys. On AC it is 1.7× slower.
3. **Two things changed on the Intel, not one.** The battery run was native Windows and the AC rerun is under WSL2. A virtual machine does not usually make memory-bound code faster, so we attribute the gain to the power source, but we did not test the two separately.
4. **On the M6, where only the power source changed, the effect is smaller.** The battery run was at most 1.39× slower (binary search at 10M uniform keys), and within 10% on 16 of 20 values. It was noisier: in 9 of its 50 rows the slowest timed run was more than 1.2× the median, against 0 of 50 on AC.
5. **The power source can matter as much as the index.** On the Intel it moved out-of-cache binary search by 1.65 to 1.87×, more than the 1.5 to 1.6× gap between `std::lower_bound` and the best B+tree in Objective 1. A cross-CPU comparison needs the power source recorded for every run.

## 5.6 Limitations

- **Two runs per laptop.** Table 5.2 gives the RMI speedup of both. The second run's speedup is 0.95 to 1.02× the main run's on the M6, 0.90 to 1.13× on the Intel, and 0.93 to 1.05× on the Ryzen, except one row. At 100K uniform keys the Ryzen's second run gives 2.3× against 3.3×; that run had a browser and an editor open.
- **Run conditions differ.**
  - The Ryzen runs were pinned. Its main run (Oct 27) did not record the compiler or the power source.
  - The Intel reruns are inside a WSL2 virtual machine. Pinning there fixes a virtual CPU, and Windows can still move it between performance and efficiency cores. On the Ryzen, WSL2 timings were unstable for this reason (`wp12/README.md`). The Intel's power plan was Balanced.
  - The M6 cannot pin threads.
  - The Ryzen's own repeat runs show how much pinning matters. Unpinned, it was 8.5% slower on the median row and up to 1.59× slower; without the warm-up run, up to 1.41× slower on one row.
  - Cross-CPU ratios under about 1.5× should therefore be read with care. The 4 to 5× cache-resident gap between the M6 and the x86 laptops and the speedup trends are far larger than this noise.
- **Noisy rows.** On AC, no M6 row has a timed run more than 1.2× its median (140 rows). The Intel has 3 such rows of 50 in its main run and 10 of 90 in its second run; the worst is 2.85×, on the oracle at 100M lognormal keys. The Ryzen has 0 of 50 and 4 of 90. Medians are robust to this.
- **Synthetic data, one learned index.** learned-index-bench covers only the RMI against binary search and the tuned searches, on uniform and lognormal keys. Objectives 1 and 2 cover the other indexes and the real SOSD datasets. `sosd-results-50M/` adds a run of the original SOSD benchmark on the Intel laptop with real data.
