## A Contributions

| Member | What they built, ran or wrote |
|---|---|
| Tuan Khang Phan | Questions 1 and 2 on the SOSD datasets (`wp12`), the tuned baselines and oracle, the hardware counter study (`wp3`), the AMD laptop runs, and assembly of the report, slides and repository. |
| Riyon Praveen | Memory against speed (question 2): `report/objective2_memory.md` and `report/objective2_tables.py`, the check of Section 5 and Table 4 against the raw results, Section 9 (related work, conclusion), the abstract, Appendices A and C, and a run of `reproduce.sh`. |
| Vishakha Tiwari | The Intel laptop runs for the cross-CPU comparison (question 4), on battery and on AC power with the tuned baselines, and the cross-check with the original SOSD benchmark at 50M keys (`sosd-results-50M/`). |
| Sevara Badriddinova | Inserts, range scans and build time with ALEX (`wp4`), the SOSD and ALEX ports to Apple Silicon, the Apple laptop runs (battery and AC power), and the first drafts of the report and slides. |

## B AI use disclosure

We used an AI coding assistant (Claude, by Anthropic) in this project. It helped write and debug the benchmark drivers and analysis scripts, ran benchmarks on the AMD laptop, drafted report and slide text from our results, and checked citations against Crossref. Every number in this report comes from a raw result file in the repository and is recomputed by a script. The team reviewed the code, results and text, and is responsible for all of it.

## C Reproducibility checklist

| | Grader's question | Where it is answered |
|---|---|---|
| ☒ | The baseline is non-ML, tuned, and run at the same budget | Section 2; Table 3; Table 4 and Figure 2 (equal size budgets) |
| ☒ | Every number reports its number of runs and a spread | Section 4; captions of Tables 3 to 5 and Figure 3; Section 7 (ALEX); Section 9 (repeat runs) |
| ☒ | At least one ablation or profile explains the result | Section 6 (counters; RMI size ablation); Section 7 (fb outlier ablation) |
| ☒ | At least one test on data, workloads, or hardware the method never saw | Section 4 (held out); Section 7 (three CPUs, inserts, range scans) |
| ☒ | Cost is reported: data, training, inference, money | Section 8 |
| ☒ | One paragraph says where this would run and what happens when it is wrong | Section 8 |
| ☒ | The README reproduces Table 3 with one command. Repository link: https://github.com/khangpt2k6/CIS4930 | `bash reproduce.sh` in the repository root |
| ☒ | AI use is disclosed in Appendix B | Appendix B |

## D Detailed write-ups

Each question has a longer write-up with full tables in the repository: `report/objective1_lookup.md` (tuned baselines on synthetic keys), `wp12/README.md` (SOSD results), `report/objective2_memory.md` (memory against speed), `report/objective3_counters.md`, `report/objective4_limitations.md`, `report/objective5_hardware.md` (three CPUs, tuned baselines per CPU, battery against AC power) and `sosd-results-50M/README.md` (the SOSD cross-check).
