# Do Learned Indexes Still Win on Modern Hardware?

CIS 4930 Machine Learning for Computer Systems (USF, Fall 2026), final project of Team 01: Tuan Khang Phan, Riyon Praveen, Vishakha Tiwari, Sevara Badriddinova.

We benchmark learned indexes (RMI, PGM-index, RadixSpline, ALEX) against tuned non-learned search (binary search with and without branches, the Eytzinger layout, interpolation search, a B+tree) and an oracle. We use the four 200M-key SOSD datasets and synthetic keys on three laptop CPUs (AMD and Intel x86, Apple ARM), and explain the results with hardware counters.

## Reproduce the main results table

```bash
bash reproduce.sh            # seconds: rebuilds Table 3 and every summary and figure from the raw results in this repo
bash reproduce.sh --rerun    # about an hour: reruns the SOSD benchmark on this machine first (see wp12/README.md)
```

Needs Python 3 with matplotlib. The rerun also needs a C++17 compiler, about 4 GB of free memory and 7 GB of disk for the data.

## Main results

**Report Table 3: mean lookup latency in ns on 200M SOSD keys (AMD Ryzen AI 7 350, median of 3 trials).**

| Dataset | `std::lower_bound` | Best tuned non-learned | Best learned (size) | Learned vs tuned | Learned vs `std::lower_bound` | Oracle |
|---|---:|---|---|---:|---:|---:|
| books | 762 | Eytzinger 279 | RadixSpline, 22 bits, error 16: **170** (41 MB) | 1.64× | 4.5× | 12 |
| fb | 749 | Eytzinger 272 | PGM, ε = 32: **327** (17 MB) | 0.83× | 2.3× | 13 |
| osm | 733 | Eytzinger 292 | RadixSpline, 24 bits, error 8: **253** (144 MB) | 1.16× | 2.9× | 13 |
| wiki | 649 | Eytzinger 233 | RadixSpline, 22 bits, error 16: **121** (17 MB) | 1.93× | 5.4× | 12 |

- Against a tuned baseline the learned lead is 1.2 to 1.9×, not the 2.3 to 5.4× measured against `std::lower_bound`; on fb the learned index loses. With at most 10 MB of index it beats a B+tree by 1.5 to 3.5×.
- Hardware counters: out of cache a learned lookup waits for 2 to 6 DRAM fills, against 8 to 10 for a B+tree; in cache its lead over `std::lower_bound` is a lead in branch misses (`report/objective3_counters.md`).
- It fails on outliers (20 keys of fb break the RMI and RadixSpline), in cache, under heavy inserts and long range scans (`report/objective4_limitations.md`).
- A fix added after the main run: an RMI root fitted without the top and bottom 0.1% of the keys takes 174 to 211 ns on fb in three trials, 1.7 to 2.2× faster than the Eytzinger layout in the same trials (`wp12/README.md`). On the Intel and Apple laptops it removes the 9× slowdown that 20 injected extreme keys cause on 98M lognormal keys (`learned-index-bench/README.md`).
- On three laptop CPUs (AC power, two runs each) the RMI's lead over binary search grows with data size: 6.5× (AMD), 7.6× (Intel) and 9.0× (Apple M6) at 100M uniform keys, and 2.3 to 2.8× over the best tuned search. On lognormal keys the M6 only ties the best tuned search, and a battery run made the Intel 1.2 to 1.9× slower out of cache (`report/objective5_hardware.md`).
- Builds repay their cost after 0.03 to 0.28 lookups per key against a B+tree.

## Deliverables

| File | What it is |
|---|---|
| `report/CIS4930_GROUP1_FINALPROJECT_REPORT.pdf` (and `.docx`) | the final report, written into the course template: abstract, sections 1 to 9 in 8 pages, references, appendices |
| `slides/CIS4930_GROUP1_FINALPROJECT_SLIDES.pptx` (and `.pdf`) | the final presentation: the two slides of the course template, with the talk script and its speakers in the notes |
| `slides/CIS4930_GROUP1_FINALPROJECT_BACKUP_SLIDES.pptx` (and `.pdf`) | the long version of the deck (30 slides), kept as backup for questions |
| `reproduce.sh` | one command for the main results table |

## Repository layout

| Folder | Question | What it holds |
|---|---|---|
| `wp12/` | 1, 2 | every index and baseline on the four SOSD datasets: mean, p50, p99, build time, size |
| `learned-index-bench/` | 1, 4 | RMI against binary search, tuned baselines and an oracle on synthetic keys, run on all three laptops (battery and AC power) |
| `wp3/` | 2 | hardware counters per lookup (Linux `perf_event_open`) |
| `wp4/` | 3 | ALEX, B+tree and PGM-index under inserts, range scans and bulk loading (Apple M6) |
| `sosd-arm64/` | 3, 4 | patches that port SOSD to Apple Silicon, and the ARM runs |
| `sosd-results-50M/` | 1, 3 | cross-check with the original SOSD benchmark and its tuned RMI on the Intel laptop: six indexes, including a hash table, on 50M keys of each dataset |
| `report/` | | the report and its builder (`report/build_report.py`, figures in `report/final_figures.py`), longer per-objective write-ups, and result summaries |
| `slides/` | | the presentation and its builder (`slides/src/final_slides.py`), its Lucide icons (`slides/figures/icons/`, written by `slides/src/export_icons.js`), and the long deck (`slides/src/final_presentation.js`, diagrams in `slides/src/diagrams.js`) |

Each benchmark folder has a README with its method and run command. Every run folder records the machine, compiler, flags, power source and data checksums, and earlier runs are never overwritten.

## Rebuild the report and slides

Both builders fill the course templates, which are not kept in this repository: copy `CIS4930_Final_Report_Template.docx` and `CIS4930_Final_Presentation_Template.pptx` from Canvas (Files) into the repository root first.

```bash
python report/build_report.py                             # course template + results -> report/CIS4930_GROUP1_FINALPROJECT_REPORT.docx and .pdf; checks the 8-page and 150-word limits (needs python-docx, matplotlib, pypdf, and Microsoft Word for the PDF)
python slides/src/final_slides.py                         # course template + results -> slides/CIS4930_GROUP1_FINALPROJECT_SLIDES.pptx (needs python-pptx, matplotlib)
cd slides/src && node final_presentation.js               # -> slides/CIS4930_GROUP1_FINALPROJECT_BACKUP_SLIDES.pptx, the long deck (npm install pptxgenjs react react-dom react-icons sharp)
```

Older material: `Project Proposal.pdf` (the proposal) and `CIS4930_GROUP1.pptx` (the Week 9 progress slide).
