"""Builds the final report from the course template.

    python report/build_report.py

It fills CIS4930_Final_Report_Template.docx (repository root) and writes report/CIS4930_GROUP1_FINALPROJECT_REPORT.docx. With Microsoft
Word installed it also writes report/CIS4930_GROUP1_FINALPROJECT_REPORT.pdf and checks the two hard limits of the template: Sections 1 to
9 end on page 8 or earlier, and the abstract has at most 150 words. The template's fonts, margins, headings, and
tables are kept as they are; only the grey guidance text is removed.

Tables 3 and 6 are computed from report/figures/objective1/wp12_summary.csv, and the figures come from
report/final_figures.py, so the report cannot drift from the results. Text markup: {b:bold} {i:italic} {c:code}
{sup:superscript}.
"""
import copy
import os
import re
import subprocess
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from docx.table import Table
from docx.text.paragraph import Paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import final_figures as F  # noqa: E402

TEMPLATE = os.path.join(ROOT, "CIS4930_Final_Report_Template.docx")
OUT_DOCX = os.path.join(HERE, "CIS4930_GROUP1_FINALPROJECT_REPORT.docx")
OUT_PDF = os.path.join(HERE, "CIS4930_GROUP1_FINALPROJECT_REPORT.pdf")
FIGDIR = os.path.join(HERE, "figures", "final")
REPO = "https://github.com/khangpt2k6/CIS4930_GROUP1_FINALPROJECT"
X = F.X
LB = "{c:std::lower_bound}"

TITLE = "Do Learned Indexes Still Win on Modern Hardware?"
MEMBERS = "Tuan Khang Phan, Riyon Praveen, Vishakha Tiwari, Sevara Badriddinova"
GROUP = "Group 01  ·  Layer of the stack: DATABASES"


# ------------------------------------------------------------------------------------- numbers from the results
def slash(vals, fmt="%.0f"):
    return " / ".join(fmt % v for v in vals)


def span(vals, fmt="%.2f"):
    return "%s to %s" % (fmt % min(vals), fmt % max(vals))


def megabytes(vals):
    return "%.1f to %.1f MB" % (min(vals) / 1e6, max(vals) / 1e6) if max(vals) < 1e7 else \
           "%.0f to %.0f MB" % (min(vals) / 1e6, max(vals) / 1e6)


def results():
    """The rows of Table 3 and the amounts of Table 6, from the SOSD summary."""
    rows = F.sosd_rows()
    pick = lambda idxs, limit=float("inf"): [F.best(rows, d, idxs, limit) for d, _ in F.DS]
    default, tuned, oracle, ours = pick(["binary_search"]), pick(F.NONLEARNED), pick(["oracle"]), pick(F.LEARNED)
    tuned10, ours10, btree = pick(F.NONLEARNED, 1e7), pick(F.LEARNED, 1e7), pick(["btree"])
    assert {r["index"] for r in tuned} == {"eytzinger"} and {r["index"] for r in tuned10} == {"btree"}
    metric = "mean latency (ns)"
    line = lambda name, rs, budget: [name, metric, "3", slash([r["mean_ns"] for r in rs]),
                                     span([r["mean_spread"] for r in rs]), budget]
    table3 = [
        line("Default: " + LB, default, "none"),
        line("Non-ML baseline: Eytzinger layout", tuned, "0.7 to 1.6 GB"),
        line("Oracle or upper bound", oracle, "none"),
        line("Ours: best learned index", ours, megabytes([r["bytes"] for r in ours])),
        line("Non-ML baseline within 10 MB: B+tree", tuned10, megabytes([r["bytes"] for r in tuned10])),
        line("Ours within 10 MB", ours10, megabytes([r["bytes"] for r in ours10])),
    ]
    lead = [t["mean_ns"] / o["mean_ns"] for t, o in zip(tuned, ours)]
    nstar, lookups, gain_b, gain_e = [], [], [], []
    for o, b, e in zip(ours, btree, tuned):
        saved = b["mean_ns"] - o["mean_ns"]
        extra = (o["build_ms"] - b["build_ms"]) * 1e6
        nstar.append(extra / saved / o["n"])
        lookups.append(extra / saved / 1e6)
        gain_b.append(saved)
        gain_e.append(e["mean_ns"] - o["mean_ns"])
    # the text of the report quotes these values
    assert ["%.2f" % v for v in lead] == ["1.64", "0.83", "1.16", "1.93"], lead
    assert span(nstar) == "0.03 to 0.28", nstar
    assert span([t["mean_ns"] / o["mean_ns"] for t, o in zip(tuned10, ours10)], "%.1f") == "1.5 to 3.5"
    assert span([d["mean_ns"] / o["mean_ns"] for d, o in zip(default, ours)], "%.1f") == "2.3 to 5.4"
    assert span([o["mean_ns"] / c["mean_ns"] for o, c in zip(ours, oracle)], "%.0f") == "10 to 26"
    table6 = [
        "200M per dataset, one per key. Cost 0: the label is the position of the key in the sorted array.",
        "0.9 to 9.0 s per index on one laptop core, no GPU. A B+tree builds in 60 to 143 ms.",
        "%s ns per lookup. %s of index." % (span([o["mean_ns"] for o in ours], "%.0f"),
                                            megabytes([o["bytes"] for o in ours])),
        "n/a. No API calls, $0.",
        "%s ns per lookup against the fastest B+tree. Against the Eytzinger layout, %.0f to %.0f ns on three "
        "datasets and −%.0f ns on fb." % (span(gain_b, "%.0f"), min(gain_e[0], gain_e[2], gain_e[3]),
                                          max(gain_e[0], gain_e[2], gain_e[3]), -gain_e[1]),
        "%s lookups per key against the B+tree, which is %.0f to %.0f million lookups. 0.07 to 0.35 per key against "
        "the Eytzinger layout, and never on fb." % (span(nstar), min(lookups), max(lookups)),
    ]
    return table3, table6


# ------------------------------------------------------------------------------------------------- the content
ABSTRACT = (
    "On every lookup, a database decides where a key lies in a sorted array, and on data larger than the cache each "
    "wrong step costs a memory access of about 100 ns. Learned indexes make this decision with a model of the key "
    f"distribution, but are usually compared with {LB}; our baseline is the best of five tuned non-learned "
    "searches, with an oracle as upper bound. On four real datasets of 200M keys, with equal queries, trials, "
    f"and size sweeps, the best learned index is 1.2 to 1.9{X} faster than that baseline on three datasets and "
    f"0.83{X} on the fourth. The gain comes from waiting for fewer dependent memory accesses (2 to 6 DRAM fills "
    "instead of 8 to 10), so it vanishes in cache and when the model is inaccurate: 20 outliers among 200M keys made "
    f"one learned index 3.2{X} slower, until its root was fitted without them.")


def content(table3, table6, fig):
    return {
        "Abstract": [("p", ABSTRACT)],
        "Introduction": [
            ("p", "Database systems spend much of their time finding keys in sorted data. Today a comparison-based "
                  "search decides where to look: a B+tree, or a binary search over the sorted array. Once the data is "
                  "larger than the cache, a bad decision is expensive. Every wrong step is a memory access of about "
                  "100 ns, and a search over 100M keys waits for 8 to 10 of them."),
            ("p", "Kraska et al. [1] proposed to let a model make this decision. A {i:learned index} predicts the "
                  "position of a key from the distribution of the data. Learning can help because real keys follow "
                  "regular distributions, so one prediction can replace most levels of a tree. It can also fail. A "
                  "model costs time to evaluate, a wrong prediction must be repaired by a search, and published "
                  f"speedups are mostly measured against {LB}, not against a tuned search. We test the idea on "
                  "current laptop CPUs against tuned non-learned searches and an oracle. We make four claims, each "
                  "at the rung we can defend."),
            ("li", "{b:X beats Y at equal budget.} The best learned index is 1.2 to 1.9" + X + " faster than the best "
                   "tuned search on three of four datasets, and slower on the fourth (Section 5)."),
            ("li", "{b:Because Z.} A learned lookup waits for 2 to 6 dependent DRAM fills, not 8 to 10 (Section 6)."),
            ("li", "{b:Except when W.} The gain is lost on outlier keys (until the root is fitted without them), on data "
                   "that fits in cache, under heavy inserts, and on one unseen CPU with skewed keys (Section 7)."),
            ("li", "{b:Pays off after N uses.} Against a B+tree, the build is repaid after 0.03 to 0.28 lookups per "
                   "key (Section 8)."),
        ],
        "Background and baselines": [
            ("p", "An index over a sorted array of 64-bit keys answers a lookup with the position of the first key "
                  "that is not smaller than the query. Every structure in this study returns that position, and our "
                  "drivers verify it for every query before timing. On a large array the cost of a lookup is "
                  "memory latency, so what matters is how many memory accesses it waits for."),
            ("p", f"Five non-learned solutions exist. {{i:Binary search}} ({LB}) needs no extra memory and makes about "
                  "log n dependent reads. {i:Branchless binary search} replaces the branch with a conditional move. "
                  "The {i:Eytzinger layout} with "
                  "prefetching [2] stores a second copy of the keys in breadth-first order, so the next levels of "
                  "the search share one prefetched cache line. {i:Interpolation search} probes where a straight line "
                  "between the two end keys places the query. "
                  " The {i:STX B+tree} [3], the implementation used by the SOSD benchmark "
                  "[4], indexes every s-th key and finishes with a binary search in the gap."),
            ("p", "The strongest of the five is our baseline (Table 1). On all four real datasets it is the Eytzinger "
                  "layout. The baselines are tuned as hard as the learned indexes. All share the driver, keys, "
                  "queries, compiler flags, and timing loop, and the B+tree gets a size sweep like each learned "
                  "index. The oracle is given the true position of each query and only reads that key. No index can "
                  "do less work, so the gap to the oracle is what a perfect model could still gain."),
            ("table", [
                [LB + ", the binary search of the C++ standard library",
                 "It has no parameters. Same compiler flags as every method.",
                 "2M queries, 3 trials. No extra memory."],
                ["Eytzinger layout with prefetch [2], the fastest of five tuned searches",
                 "All five run in our driver. The B+tree is swept over six sizes (every 8th to 8192nd key, 0.4 to "
                 "426 MB).",
                 "2M queries, 3 trials. A second copy of the keys (1.6 GB)."],
                ["Our driver: the true position is given, and the lookup reads that key",
                 "Nothing to tune.",
                 "2M queries, 3 trials. No extra memory."],
            ], {"keep_first": True, "whole": True}),
            ("cap", "{b:Table 1: Baselines.} The budget is the number of timed queries and trials, and the extra "
                    "memory, in the same units as for the learned indexes."),
        ],
        "Approach": [
            ("p", "A learned index treats a lookup as a regression problem (Figure 1). The model maps a key to its "
                  "position, which is the cumulative distribution function of the keys scaled by n. The input is "
                  "the 64-bit key. The label is the position of the key in the sorted array, so every key is a "
                  "labelled example at no cost: 200M labels per dataset. Training is one fit over the sorted keys at "
                  "build time, on one core. One inference is a few arithmetic operations, followed by a search in a "
                  "small window around the prediction. The window is an error bound: our RMI records the largest "
                  "error of each leaf at build time, and the PGM-index and RadixSpline are built to stay within "
                  "a chosen error ε, so the window always contains the answer."),
            ("fig", fig["approach"], 6.3),
            ("cap", "{b:Figure 1: A learned index.} The model, a set of linear pieces, predicts the position p of the "
                    "query key. Every key lies within ε of its prediction, so a search of the array within "
                    "p ± ε finds the true position."),
            ("p", "We evaluate four learned indexes, each with a setting that trades memory for accuracy. The "
                  "{i:RMI} [1] is a linear root model that routes a key to one of many linear leaf models (6 leaf "
                  "counts, n/32 to n/32768). The {i:PGM-index} [5] fits recursive linear segments with error at most "
                  "ε (5 values, 8 to 2048). {i:RadixSpline} [6] fits an error-bounded spline and finds the "
                  "segment through a table over key prefixes (6 settings). {i:ALEX} [7] is an adaptive tree of linear "
                  "models over gapped arrays that accepts inserts. It keeps no error bound and searches outward "
                  "from its prediction. We use it for the update experiments."),
            ("p", "We wrote the RMI, the benchmark drivers, the tuned binary searches, the oracle, the counter "
                  "harness, and the analysis scripts. We reused the authors' code for the PGM-index, RadixSpline, "
                  "and ALEX (commits c6fcf3d, ab96aa5, and 4370da6, linked in the references), the STX B+tree 0.9 "
                  "[3], and the SOSD datasets [8]."),
        ],
        "Experimental setup": [
            ("table", [
                ["AMD Ryzen AI 7 350 (8 cores, 16 MB L3, 15.3 GB): main results and counters. Intel Core i7-1355U "
                 "(10 cores, 12 MB L3, 16 GB) and Apple M6 (16 GB): transfer. One thread, AC power."],
                ["AMD: Windows 11, MinGW g++ 16.1, {c:-O3 -march=native}. Counters: Ubuntu 24.04 under WSL2, g++ "
                 "13.3. Intel: Ubuntu 26.04 under WSL2, g++ 15.2. Apple: macOS 27.2, Apple clang 17."],
                ["Four SOSD datasets [4, 8] of 200M 64-bit keys: books, fb, osm, wiki (90.4M distinct). Synthetic "
                 "uniform and lognormal keys, 100K to 100M. 2M lookups of existing keys, drawn at random with a "
                 "fixed seed, the same for every index."],
                ["The code and the size sweeps were fixed on the AMD laptop. Held out: the Intel and Apple laptops, "
                 "the insert workloads, and the range scans."],
                ["1 warm-up pass, then the median of 5 timed passes. SOSD numbers are the median of 3 such trials. "
                 "Spread is the slowest trial divided by the fastest."],
                ["Same driver, keys, queries, flags, and pinned core for every method. Every learned index and the "
                 "B+tree get 5 or 6 sizes. We report the best setting, and the best setting within 10 MB."],
            ], {"keep_first": True}),
            ("cap", "{b:Table 2: Setup.}"),
            ("p", "The metric is the mean lookup latency over all 2M lookups in a loop. Consecutive lookups are "
                  "independent, so the core can overlap their memory accesses. For the tail (p99) we time each "
                  "lookup alone and subtract the cost of the timer, 20 to 30 ns."),
        ],
        "Is it better?": [
            ("p", f"Table 3 and Figure 2 answer question 1. Against {LB}, the customary reference, the best learned "
                  f"index is 2.3 to 5.4{X} faster. Our contribution is the gap to the best non-ML row, and it is "
                  f"much smaller: 1.64{X} on books, 1.16{X} on osm, and 1.93{X} on wiki. On fb the learned index is "
                  f"slower (0.83{X}). The best learned index is still 10 to 26{X} slower than the oracle, so more "
                  "accurate models have room to improve."),
            ("table", table3, {"widths": [2080, 1800, 600, 2160, 1320, 1400], "whole": True}),
            ("cap", "{b:Table 3: Main results} on 200M SOSD keys (AMD laptop). Medians are listed in the "
                    "order books / fb / osm / wiki, and spread and budget are ranges over the four datasets. The budget "
                    "is the extra memory. Every method sees the same 2M queries and 3 trials. {c:bash reproduce.sh} "
                    "rebuilds this table."),
            ("p", "The Eytzinger layout buys its speed with a full copy of the keys. At equal memory the learned "
                  "indexes win clearly. Within 10 MB of extra memory, which is 0.6% of the size of the keys, the "
                  "best non-learned option is a B+tree over every 512th key, and the best learned index is 1.5 to "
                  f"3.5{X} faster (last two rows of Table 3). With 1 MB the lead is 1.2 to 2.7{X}."),
            ("fig", fig["main"], 6.3),
            ("cap", "{b:Figure 2: Mean lookup latency} of the default, the best non-ML baseline, the best learned "
                    "index, and the oracle (median of 3 trials). The number above each group is the speedup of the "
                    "learned index over the baseline."),
            ("p", "Interpolation search, the untrained one-line model, is the best non-learned search on 100M "
                  f"uniform keys (252 ns), and the RMI is still 2.5{X} faster there. On lognormal keys and on all "
                  f"four real datasets it is 1.6 to 2.9{X} slower than {LB}. A single line is enough only for "
                  "uniform data. The benefit of a learned index comes from fitting many local models."),
        ],
        "Why it works": [
            ("p", "We read hardware counters around the lookup loop on the AMD laptop under Linux, on uniform keys "
                  "(median of 3 trials, latency spread 1.04 to 1.60, counts within 20%). At 100M keys the data lives "
                  "in DRAM. The RMI fetches 2.3 cache lines from DRAM per lookup, RadixSpline 3.2, and the PGM-index "
                  "5.3. A B+tree waits for 8.3 fetches and a branchless search for 8.8, one after another, because "
                  "the address of each fetch comes from the previous one. Latency follows these counts: 96, 128, "
                  "and 228 ns for the learned indexes, against 832 ns for the B+tree."),
            ("p", f"Total memory traffic is not what decides. {LB} fetches over 40 lines, mostly on speculative paths "
                  "that it later discards, and is still faster (707 ns) than the branchless search (1,094 ns). This "
                  "refines the explanation of SOSD [4]: latency is set by the number of misses that a lookup must "
                  "wait for in sequence."),
            ("p", "At 100K keys no index reaches DRAM, and a different cost decides. Across six indexes and two key "
                  f"distributions, cycles per lookup track branch misses: cycles ≈ 92 + 29 {X} misses (r = "
                  f"0.97, 12 points). The RMI beats {LB} (38 against 118 ns) because it mispredicts 1.6 times per "
                  "lookup instead of 9.4. A branchless search removes the mispredictions and beats every index "
                  "(26 ns)."),
            ("p", "Table 4 removes one part at a time. Lost accuracy turns directly into memory traffic and latency. "
                  "Timing lookups one at a time removes a fifth of the lead, because several short learned lookups "
                  "are in flight at once. Without DRAM accesses the gain is gone."),
            ("table", [
                ["Full method", "RMI with 1.5M leaves (37 MB) on 100M lognormal keys",
                 "174 ns, 6.2 DRAM fills per lookup", "reference"],
                ["Less accurate model", "24K leaves (0.6 MB). The average search window grows from 2{sup:6.6} to "
                                        "2{sup:11.9} keys.",
                 "437 ns, 32.9 DRAM fills per lookup", f"2.5{X} slower, 5.3{X} more fills"],
                ["No overlap between lookups", "Each lookup is timed alone (best learned index on books and wiki).",
                 f"Lead over the tuned search: 1.31{X} and 1.47{X}", f"down from 1.64{X} and 1.93{X}"],
                ["No DRAM access", "100K uniform keys, which fit in the L2 cache",
                 "RMI 38 ns, branchless search 26 ns", f"from 11{X} faster at 100M keys to 0.68{X}"],
            ], {"widths": [2100, 3260, 2100, 1900], "whole": True}),
            ("cap", "{b:Table 4: Ablation or attribution.} Each row changes one thing and reports its own reference."),
        ],
        "Where it fails, and does it transfer?": [
            ("p", "The advantage depends on the input class (Table 5). The keys of books and wiki follow smooth "
                  "distributions, and RadixSpline wins clearly. The keys of osm are hard to model: RadixSpline needs "
                  f"144 MB to beat the tuned search by 1.16{X}. The worst case is fb, where two of the three learned "
                  f"indexes fail. The RMI is barely faster than {LB} (705 against 749 ns)."),
            ("p", "The cause is 20 keys out of 200M (Figure 3). Of the keys of fb, 99.9999% lie below 2{sup:37}, but "
                  "20 lie between 2{sup:40} and 2{sup:64}. They pull the least-squares root of the RMI almost flat: "
                  "with 1.56M leaves, the root sends all but 20 of the 199,999,999 keys to a single leaf. Removing "
                  "the 20 keys makes the RMI 3.2" + X + " faster (733 to 228 ns) and RadixSpline 2.7" + X + " faster "
                  "(599 to 218 ns). The PGM-index bounds the error of every segment and is not affected. The "
                  "tuned RMI of the original SOSD benchmark does not fail: it is 4.0" + X + " faster than binary "
                  "search on fb (Intel laptop, 50M keys, 30 runs)."),
            ("fig", fig["fb"], 6.3),
            ("cap", "{b:Figure 3: Effect of 20 outlier keys on fb.} (a) Fitted to all keys, the root of the RMI is "
                    "almost flat over the range that holds the data. (b) Mean latency of the best setting with and "
                    "without the 20 keys (medians of 3 trials, spread at most 1.44)."),
            ("p", "After the main run we changed only the root: it is fitted without the lowest and highest 0.1% "
                  "of the keys. On fb the RMI then takes 174 to 211 ns in three trials, 1.7 to 2.2" + X + " faster "
                  "than the Eytzinger layout in the same trials. The fix was designed on fb, so we tested it on "
                  "the two unseen laptops: it removes the 9" + X + " slowdown that 20 injected extreme keys cause "
                  "on 98M lognormal keys, and costs at most 5% on clean keys."),
            ("p", "Three more cases fail. While the keys fit in cache, a tuned search beats the RMI by 1.1 to 3.6"
                  + X + ". The tail is worse than the mean: on wiki the RMI is close to RadixSpline in the mean (126 "
                  "against 121 ns), but its p99 is 1,503 ns, 1.9" + X + " higher, because it bounds its error only "
                  "per leaf. And updates erase the lead: on the Apple laptop, ALEX leads the B+tree by 6.2" + X +
                  " on books without inserts and ties it at 90% inserts on osm (10M keys, 3 trials, spread at "
                  "most 1.28)."),
            ("p", "For transfer we ran the same code and sweeps, without retuning, on two unseen laptops, twice each "
                  "on AC power (median of 5 runs, the two runs agree within 13%). The lead of the RMI over binary "
                  "search grows on all three once the keys exceed the cache: 6.5" + X + " on the AMD, 7.6" + X +
                  " on the Intel, and 9.0" + X + " on the Apple M6 at 100M uniform keys. Transfer is not complete. "
                  "On 100M lognormal keys the RMI beats the best tuned search by 1.5" + X + " on the AMD and 2.3" + X +
                  " on the Intel, but only ties it on the M6."),
            ("table", [
                ["Original workloads: books, osm, wiki", "yes", "Best learned index: 170, 253, 121 ns",
                 f"1.64{X}, 1.16{X}, 1.93{X} faster"],
                ["Worst input class: fb, 20 outlier keys", "yes", "RMI 705 ns. Best learned index (PGM-index) 327 ns",
                 f"0.83{X}, slower"],
                ["Small data: 100K to 1M keys, in cache", "yes", "RMI 41 to 120 ns", f"0.28 to 0.88{X}, slower"],
                ["New workload: 90% inserts (ALEX, osm)", "no", "5.7 M operations/s", f"1.04{X}, a tie with the B+tree"],
                ["New workload: 1,000-key scans (ALEX, osm)", "no", "1,529 ns per scan",
                 f"0.67{X}, slower than the B+tree"],
                ["New hardware: Intel Core i7-1355U", "no", "RMI 122 ns at 100M uniform keys", f"2.8{X} faster"],
                ["New hardware: Apple M6", "no", "RMI 32 ns (uniform), 73 ns (lognormal)",
                 f"2.3{X} faster, and 1.04{X} (a tie)"],
            ], {"widths": [3000, 1300, 2600, 2460]}),
            ("cap", "{b:Table 5: Failure cases and transfer.} Seen in training means that the code and the size "
                    "sweeps were fixed on that setting. The baseline is the best tuned non-learned search of the same "
                    "run, or the B+tree for the ALEX workloads."),
        ],
        "Cost and deployment": [
            ("table", [[v] for v in table6], {"keep_first": True}),
            ("cap", "{b:Table 6: Cost.} Inference is the lookup itself, so the gain per use is already net of "
                    "inference."),
            ("p", "A learned index would run inside a storage engine, over sorted data that is written once and read "
                  "many times, such as the immutable sorted files of a log-structured store. The model runs on "
                  "every lookup, and the build runs once per file, at each compaction. A wrong prediction cannot return a wrong answer, because the final search "
                  "always covers the error of the model. The practical risk is a slowdown, as on "
                  "fb, so a system should keep a tuned search as a fallback. Retraining is a rebuild, which takes "
                  "seconds."),
        ],
        "Related work, limitations, conclusion": [
            ("p", "{b:Related work.} Kraska et al. [1] introduced learned indexes and the RMI and reported mean lookup "
                  "times against a B+tree. We re-evaluate the RMI against tuned searches and an oracle, and add the "
                  "tail latency. SOSD [4] made the comparison repeatable on real datasets and ranked cache misses as "
                  "the main cost. We reuse its datasets and B+tree, add tuned searches, an oracle, and three laptop "
                  "CPUs, and find that the misses a lookup waits for in sequence set the latency, not the total. "
                  "For the PGM-index [5] and RadixSpline [6] we add a sweep at equal memory against a tuned B+tree, "
                  "and the 20 outlier keys of fb, which break RadixSpline but not the PGM-index. ALEX [7] makes a learned index updatable. We find that 90% inserts on hard "
                  "data erase its lead. Wongkham et al. [9] evaluated updatable learned indexes under concurrency. "
                  "We use one thread, but add tuned baselines and an ARM CPU. Kornaropoulos et al. [10] showed that "
                  "crafted keys can poison a learned index. We observe a similar slowdown from 20 natural outliers. "
                  "The Eytzinger layout of Khuong and Morin [2] is our strongest baseline."),
            ("p", "{b:Limitations.} The scope is single-threaded lookups of existing keys on three laptops. The AMD "
                  "runs had other applications open, and "
                  "the median of 3 trials differs from each undisturbed trial by at most 8%. The fb ablation ran on "
                  "battery and is compared only within itself. The Intel runs execute inside a Linux VM, and the "
                  "Apple laptop cannot pin threads. We therefore draw conclusions only from gaps of about 1.5" + X +
                  " or more, or from ratios within one run. Several threads or a server CPU could change the size "
                  "of the gap."),
            ("p", "{b:Conclusion.} We reach rung 4. On large, read-mostly data the best learned index beats the best "
                  "tuned search by 1.2 to 1.9" + X + " on three of four datasets because each lookup waits for fewer "
                  "DRAM accesses, except on outliers, in cache, and under heavy updates, and its build is repaid "
                  "within 0.03 to 0.28 lookups per key. The next team should try the trimmed root in the full sweep, "
                  "lookups that depend on each other, and hardware counters on the Intel and Apple CPUs."),
        ],
        "References": [("ref", r) for r in (
            "[1] T. Kraska, A. Beutel, E. H. Chi, J. Dean, and N. Polyzotis, \"The case for learned index structures,\" "
            "in {i:Proc. ACM SIGMOD Int. Conf. Management of Data}, 2018, pp. 489-504, doi: 10.1145/3183713.3196909.",
            "[2] P.-V. Khuong and P. Morin, \"Array layouts for comparison-based searching,\" {i:ACM J. Experimental "
            "Algorithmics}, vol. 22, 2017, doi: 10.1145/3053370.",
            "[3] T. Bingmann, \"STX B+ Tree C++ Template Classes,\" version 0.9, 2013. [Online]. Available: "
            "https://panthema.net/2007/stx-btree/",
            "[4] R. Marcus, A. Kipf, A. van Renen, M. Stoian, S. Misra, A. Kemper, T. Neumann, and T. Kraska, "
            "\"Benchmarking learned indexes,\" {i:Proc. VLDB Endowment}, vol. 14, no. 1, pp. 1-13, 2020, doi: "
            "10.14778/3421424.3421425.",
            "[5] P. Ferragina and G. Vinciguerra, \"The PGM-index: a fully-dynamic compressed learned index with "
            "provable worst-case bounds,\" {i:Proc. VLDB Endowment}, vol. 13, no. 8, 2020, doi: "
            "10.14778/3389133.3389135. Code: https://github.com/gvinciguerra/PGM-index",
            "[6] A. Kipf, R. Marcus, A. van Renen, M. Stoian, A. Kemper, T. Kraska, and T. Neumann, \"RadixSpline: a "
            "single-pass learned index,\" in {i:Proc. aiDM Workshop at SIGMOD}, 2020, doi: 10.1145/3401071.3401659. "
            "Code: https://github.com/learnedsystems/RadixSpline",
            "[7] J. Ding, U. F. Minhas, J. Yu, C. Wang, J. Do, Y. Li, H. Zhang, B. Chandramouli, J. Gehrke, D. "
            "Kossmann, D. Lomet, and T. Kraska, \"ALEX: an updatable adaptive learned index,\" in {i:Proc. ACM SIGMOD "
            "Int. Conf. Management of Data}, 2020, doi: 10.1145/3318464.3389711. Code: "
            "https://github.com/microsoft/ALEX",
            "[8] R. Marcus et al., \"SOSD datasets (books, fb, osm, wiki; 200M uint64 keys each),\" Harvard Dataverse, "
            "doi: 10.7910/DVN/JGVF9A.",
            "[9] C. Wongkham, B. Lu, C. Liu, Z. Zhong, E. Lo, and T. Wang, \"Are updatable learned indexes ready?,\" "
            "{i:Proc. VLDB Endowment}, vol. 15, no. 11, pp. 3004-3017, 2022, doi: 10.14778/3551793.3551848.",
            "[10] E. M. Kornaropoulos, S. Ren, and R. Tamassia, \"The price of tailoring the index to your data: "
            "poisoning attacks on learned index structures,\" in {i:Proc. ACM SIGMOD Int. Conf. Management of Data}, "
            "2022, pp. 1331-1344, doi: 10.1145/3514221.3517867.")],
        "Contributions": [
            ("p", "All four members wrote and reviewed this report. The table lists the other work of each member."),
            ("table", [
                ["Tuan Khang Phan", "Project lead. The SOSD benchmark driver and the lookup and "
                 "memory results ({c:wp12/}, Tables 3 and 6, Figures 2 and 3), the tuned searches and the oracle, the "
                 "hardware counter study ({c:wp3/}, Table 4), the fb outlier analysis "
                 "({c:wp12/scripts/fb_root_model.py}), the trimmed-root RMI and the outlier test, the AMD laptop runs, "
                 "{c:reproduce.sh}, and the assembly of "
                 "this report and the repository."],
                ["Riyon Praveen", "The memory against speed analysis ({c:report/objective2_memory.md}, "
                 "{c:report/objective2_tables.py}), the check of Section 5 against the raw results, the related work "
                 "and conclusion text, the abstract, and a run of {c:reproduce.sh}."],
                ["Vishakha Tiwari", "The final presentation slides and the talk script "
                 "({c:slides/CIS4930_GROUP1_FINALPROJECT_SLIDES.pptx}). The Intel laptop runs for the cross-CPU comparison, on battery "
                 "and on AC power with the tuned baselines ({c:learned-index-bench/results/}), the cross-check with the original "
                 "SOSD benchmark at 50M keys ({c:sosd-results-50M/}), and the outlier test on the Intel laptop."],
                ["Sevara Badriddinova", "Inserts, range scans, and build time with ALEX ({c:wp4/}), the SOSD and ALEX "
                 "ports to Apple Silicon ({c:sosd-arm64/}), the Apple M6 runs on battery and on AC power, the "
                 "outlier test on the Apple M6 with a fix to the error bounds of the RMI, and the first drafts "
                 "of the report and slides."],
            ], {"whole": True}),
        ],
        "AI use disclosure": [
            ("p", "We used Claude Code (Anthropic) to assist with writing and debugging benchmark drivers and "
                  "analysis scripts, running benchmarks, and comparing experimental results. Every number in this "
                  "report comes from a raw result file in the repository and is recomputed by a script. The team "
                  "reviewed and verified the code and results and takes full responsibility for the work."),
        ],
        "Reproducibility checklist": [("checklist", None)],
    }


# ------------------------------------------------------------------------------------------------ docx helpers
TOKEN = re.compile(r"\{(b|i|c|sup):([^{}]*)\}")


def add_runs(par, text, size=None, bold=None):
    """Append `text` to a paragraph, turning the {b:} {i:} {c:} {sup:} marks into formatted runs."""
    pos = 0
    pieces = []
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            pieces.append((None, text[pos:m.start()]))
        pieces.append((m.group(1), m.group(2)))
        pos = m.end()
    if pos < len(text):
        pieces.append((None, text[pos:]))
    for kind, s in pieces:
        run = par.add_run(s)
        if size:
            run.font.size = Pt(size)
        if bold or kind == "b":
            run.font.bold = True
        if kind == "i":
            run.font.italic = True
        if kind == "sup":
            run.font.superscript = True
        if kind == "c":
            run.font.name = "Courier New"
            run._r.get_or_add_rPr().rFonts.set(qn("w:cs"), "Courier New")
            run.font.size = Pt((size or 11) - 1)
    return par


def clear(par):
    for r in list(par._p):
        if r.tag != qn("w:pPr"):
            par._p.remove(r)


def set_cell(cell, text, bold=False):
    first, rest = cell.paragraphs[0], cell.paragraphs[1:]
    for p in rest:
        p._p.getparent().remove(p._p)
    clear(first)
    add_runs(first, text, size=10, bold=bold)


def fill_table(table, rows, opts):
    """Write `rows` into the body rows of a template table, adding or removing rows to fit.

    keep_first: the first column keeps the template's labels, and `rows` holds the other columns.
    """
    if "widths" in opts:
        for gc, w in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), opts["widths"]):
            gc.set(qn("w:w"), str(w))
    body = table.rows[1:]
    while len(body) < len(rows):
        table._tbl.append(copy.deepcopy(body[-1]._tr))
        body = table.rows[1:]
    for extra in body[len(rows):]:
        table._tbl.remove(extra._tr)
    if "widths" in opts:
        for row in table.rows:
            for cell, w in zip(row.cells, opts["widths"]):
                cell._tc.tcPr.find(qn("w:tcW")).set(qn("w:w"), str(w))
    for row, values in zip(table.rows[1:], rows):
        cells = row.cells
        offset = 1 if opts.get("keep_first") else 0
        for k, value in enumerate(values):
            set_cell(cells[k + offset], value, bold=(k + offset == 0))
        for cell in cells:
            for par in cell.paragraphs:
                par.paragraph_format.space_after = Pt(1)
    keep_together(table, opts.get("whole", False))


def keep_together(table, whole):
    """Keep a table on one page (`whole`), or at least never leave one row alone at a page break."""
    rows = table.rows
    for i, row in enumerate(rows[:-1]):
        if whole or i <= 1 or i == len(rows) - 2:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.keep_with_next = True


def tick_checklist(table):
    for row in table.rows[1:]:
        box, label = row.cells
        set_cell(box, "☒")
        if "Repository link" in label.text:
            set_cell(label, label.text.strip() + " " + REPO + " ({c:bash reproduce.sh})")
    keep_together(table, True)


def build_docx(doc, blocks_by_heading):
    body = doc.element.body
    els = [e for e in body.iterchildren() if e.tag in (qn("w:p"), qn("w:tbl"))]
    is_heading = lambda e: e.tag == qn("w:p") and Paragraph(e, doc).style.name == "Heading 1"
    heads = [i for i, e in enumerate(els) if is_heading(e)]

    # title block: header line, title, members, group line, then the "how to use" note, which goes
    front = [Paragraph(e, doc) for e in els[:heads[0]]]
    front[1].runs[0].text = TITLE
    front[2].runs[0].text = MEMBERS
    for r in front[3].runs[1:]:
        r._r.getparent().remove(r._r)
    front[3].runs[0].text = GROUP
    for p in front[4:]:
        body.remove(p._p)

    for n, i in enumerate(heads):
        head = Paragraph(els[i], doc)
        for r in list(head.runs):  # the page budget next to each heading is guidance, 8 pt
            if r.font.size is not None and r.font.size.pt == 8:
                r._r.getparent().remove(r._r)
        key = re.sub(r"^(\d+|[A-C])\s+", "", head.text.strip())
        section = els[i + 1:heads[n + 1] if n + 1 < len(heads) else len(els)]
        tables = [Table(e, doc) for e in section if e.tag == qn("w:tbl")]
        for e in section:
            body.remove(e)
        if key == "References":
            head.paragraph_format.page_break_before = True
        anchor = head._p
        for block in blocks_by_heading[key]:
            kind = block[0]
            if kind in ("table", "checklist"):
                table = tables.pop(0)
                if kind == "checklist":
                    tick_checklist(table)
                else:
                    fill_table(table, block[1], block[2])
                new = table._tbl
            else:
                par = doc.add_paragraph()
                fmt = par.paragraph_format
                if kind == "p":
                    add_runs(par, block[1])
                elif kind == "li":
                    add_runs(par, "- " + block[1])
                    fmt.left_indent, fmt.first_line_indent, fmt.space_after = Inches(0.17), Inches(-0.17), Pt(3)
                elif kind == "cap":
                    add_runs(par, block[1], size=9)
                    fmt.space_before, fmt.space_after = Pt(4), Pt(8)
                elif kind == "ref":
                    add_runs(par, block[1], size=10)
                    fmt.left_indent, fmt.first_line_indent, fmt.space_after = Inches(0.32), Inches(-0.32), Pt(4)
                elif kind == "fig":
                    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    par.add_run().add_picture(block[1], width=Inches(block[2]))
                    fmt.keep_with_next, fmt.space_after = True, Pt(0)
                new = par._p
            anchor.addnext(new)
            anchor = new
        assert not tables, "unused template table under " + key


# ------------------------------------------------------------------------------------------------------ output
def to_pdf(docx_path, pdf_path):
    script = ("$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
              "try { $d = $w.Documents.Open('%s', $false, $true); $d.ExportAsFixedFormat('%s', 17); $d.Close($false) } "
              "finally { $w.Quit() }" % (docx_path, pdf_path))
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)


def check(pdf_path):
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(pdf_path).pages]
    # the References heading starts a new page; the extracted text of a page may begin with its page number
    refs = next(i for i, t in enumerate(pages) if re.match(r"\s*\d*\s*References", t))
    words = len(re.sub(r"\{\w+:([^{}]*)\}", r"\1", ABSTRACT).split())
    print("%s: %d pages, sections 1 to 9 end on page %d, abstract %d words" % (
        os.path.relpath(pdf_path, ROOT), len(pages), refs, words))
    assert refs <= 8, "sections 1 to 9 are longer than 8 pages"
    assert words <= 150, "the abstract is longer than 150 words"


def main():
    if not os.path.exists(TEMPLATE):
        sys.exit("missing %s: copy the report template from Canvas (Files) into the repository root"
                 % os.path.basename(TEMPLATE))
    F.style()
    os.makedirs(FIGDIR, exist_ok=True)
    fig = {k: os.path.join(FIGDIR, "fig_%s.png" % k) for k in ("approach", "main", "fb")}
    F.approach(fig["approach"], 6.3, 2.15)
    F.main_plot(fig["main"], 6.3, 2.05)
    F.fb_outliers(fig["fb"], 6.3, 1.78)
    table3, table6 = results()
    doc = docx.Document(TEMPLATE)
    build_docx(doc, content(table3, table6, fig))
    doc.save(OUT_DOCX)
    print("wrote", os.path.relpath(OUT_DOCX, ROOT))
    try:
        to_pdf(OUT_DOCX, OUT_PDF)
    except (OSError, subprocess.CalledProcessError) as e:
        print("no PDF: Microsoft Word is needed for the conversion (%s)" % e)
        return
    check(OUT_PDF)


if __name__ == "__main__":
    main()
