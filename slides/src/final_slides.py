"""Builds the final presentation, slides/CIS4930_GROUP1_FINALPROJECT_SLIDES.pptx, from the course template.

    python slides/src/final_slides.py

The deck is the two slides of CIS4930_Final_Presentation_Template.pptx (copy it from Canvas into the repository root)
with their boxes filled in. No box is moved, resized, or restyled, and each picture box takes one image. The two
figures come from report/final_figures.py, which reads the result summaries in report/figures/. The talk script, with
the speaker of each part, goes into the notes under the template's rules block.
"""
import os
import sys

from pptx import Presentation

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "report"))
import final_figures as F  # noqa: E402

TEMPLATE = os.path.join(ROOT, "CIS4930_Final_Presentation_Template.pptx")
FIG = os.path.join(ROOT, "slides", "figures")
OUT = os.path.join(ROOT, "slides", "CIS4930_GROUP1_FINALPROJECT_SLIDES.pptx")
X = F.X

# Template slide 1, "the question". Keys are the placeholder ids of the layout.
QUESTION = {
    101: "Do Learned Indexes Still Win on Modern Hardware?",
    102: "Tuan Khang Phan, Riyon Praveen, Vishakha Tiwari, Sevara Badriddinova",
    105: "01",
    106: "DATABASES",
    108: "learned model",
    # 1 The decision
    112: "A storage engine must find the position of a key in a large sorted array. Today a B+tree or a binary search "
         "decides, and every wrong step is a DRAM read of about 100\u00a0ns.",
    # 2 Beat what, exactly?
    115: "Strongest non-ML baseline: the Eytzinger layout with prefetch (Khuong and Morin), the fastest of five tuned "
         "searches. The B+tree gets the same six-size sweep as each learned index. Oracle: it reads only the true key, "
         "12 to 13\u00a0ns. A learned index counts as better only if it beats the fastest of these.",
    # 3 Our approach (text under the diagram)
    120: "Models: RMI, PGM-index, RadixSpline, ALEX. Input: a 64-bit key. Label: its position in the sorted array, so "
         "labels are free. One fit per size, five or six sizes per index. A short search finds the exact position.",
    # 4 Setup
    123: "Four 200M-key SOSD datasets (books, fb, osm, wiki) and synthetic keys. Three laptops: AMD, Intel, Apple M6. "
         "Code and sweeps were fixed on the AMD laptop. Held out: Intel, M6, inserts, and scans. 2M lookups, 1 warm-up "
         "pass, median of 3 trials.",
    # Our claim
    126: f"Learned indexes beat the best tuned search by 1.2 to 1.9{X} on three of four datasets, because they wait "
         "for fewer DRAM fills.",
    # Equal budget strip
    131: "same keys, 2M queries",
    133: "1 core, same timing loop",
    135: "n/a: no GPU, no API",
    137: "same size sweep as ours",
}

# Template slide 2, "the evidence".
EVIDENCE = {
    114: f"1.2 to 1.9{X} over the best tuned search on 3 of 4 datasets, and 0.83{X} on fb.",
    115: "AMD laptop, 200M keys, median of 3 trials, spread 1.01 to 1.23 (fb up to 1.86). Same driver, keys, and queries "
         "for all methods. Held out: Intel, M6, inserts, scans.",
    # 6 Why it works
    118: "Out of cache, a learned lookup waits for 2 to 6 DRAM fills. A B+tree or a branchless search waits for 8 to 10 "
         "in a row. Shrinking the RMI model raises fills from 6.2 to 32.9 and latency from 174 to 437 ns.",
    # 7 Where it fails, and transfer
    121: "Twenty of 200M fb keys flatten our RMI: 733 ns, and 228 ns without them. A root fitted without the extreme "
         "0.1% of keys repairs it (174 to 211 ns), also on the unseen Intel and M6. Unseen CPUs: the RMI beats "
         f"binary search by 7.6{X} (Intel) and 9.0{X} (M6), but on lognormal keys the M6 only ties the tuned search. "
         "In cache, a tuned search wins.",
    # 8 Cost and deployment
    124: "The build is repaid after 0.03 to 0.28 lookups per key against a B+tree, and never against Eytzinger on fb. "
         "It fits immutable sorted files rebuilt at compaction. A bad prediction only widens the search, so keep a "
         "fallback.",
    # The one insight
    127: f"Tune the baseline first: 2.3 to 5.4{X} becomes 1.2 to 1.9{X}. Then check the data: 20 outlier keys decided "
         "fb.",
    # Claim ladder strip: yes or no, and where the evidence is in the report
    132: "Yes, Sections 4 to 7",
    134: "Yes, Section 5 (not fb)",
    136: "Yes, Section 6",
    138: "Yes, Section 7",
    140: "Yes, Section 8, Table 6",
}

NOTES_QUESTION = """
[TUAN, about 1 min] Storage engines spend much of their time finding a key in sorted data. Kraska et al. proposed replacing the tree with a model that predicts the position. Reported gains were measured mostly against std::lower_bound. We ask: does the gain survive against the best tuned search, on today's hardware?

[TUAN] Our baselines are five non-ML searches, including the Eytzinger layout and a B+tree swept over six sizes, plus an oracle that already knows the answer. A learned index counts as better only if it beats the fastest of these.

[SEVARA or RIYON] The approach: a model maps a key to its position, which is the key's rank in the sorted array, so labels are free. We test RMI, PGM-index, RadixSpline and ALEX. The search covers the error bound of the model, so the answer is always inside the search window.

[VISHAKHA, about 40 s] Setup. We used four 200M-key SOSD datasets plus synthetic keys, and three laptops: AMD, Intel and Apple M6. We fixed the code and parameter sweeps on the AMD laptop, so the Intel and Apple runs, the inserts and the range scans are held-out tests. Every method gets the same keys, the same 2M queries, one core and the same timing loop. No GPU or API cost applies. Each index gets a size sweep, and SOSD numbers are the median of 3 trials.

[ALL] Our claim: learned indexes win by 1.2 to 1.9x once the baseline is tuned, not 2.3 to 5.4x, and only on large, read-mostly data."""

NOTES_EVIDENCE = """
[TUAN, about 1 min] Is it better? Yes, but by less. Against std::lower_bound the best learned index is 2.3 to 5.4x faster; against the best tuned search, 1.2 to 1.9x, and slower on fb. At equal memory it beats a B+tree by 1.5 to 3.5x. Oracle: 12 to 13 ns, so accuracy still has room.

[TUAN] Why? Hardware counters show a learned lookup waits for 2 to 6 DRAM fills out of cache, versus 8 to 10 dependent fills for a B+tree. Shrinking the RMI's model raises fills from 6.2 to 32.9.

[VISHAKHA, about 1 min 15 s] Where it fails, and transfer. On fb, 20 outlier keys out of 200M flatten our RMI. It takes 733 ns, and 228 ns once they are removed. I ran the original SOSD benchmark on the Intel laptop at 50M keys, with 5 of those outliers kept. Its tuned RMI is 4.0x faster than binary search on fb (232 vs 934 ns), so the flaw is our linear root, not RMIs in general. We then fitted the root without the extreme 0.1 percent of keys. That repairs fb: 174 to 211 ns in three trials, ahead of Eytzinger. On the Intel and M6 laptops the same fix removes a 9x slowdown from 20 injected outlier keys. For transfer, the RMI beats binary search at 100M keys by 6.5x on AMD, 7.6x on Intel and 9.0x on the M6. Two cautions: on the M6 it only ties the best tuned search on lognormal keys, and our first Intel run, on battery, overstated the gain at 9.4x instead of 7.6x. In cache, tuned searches win.

[RIYON or SEVARA] Cost. A build is repaid after 0.03 to 0.28 lookups per key against a B+tree. It fits immutable sorted files rebuilt at compaction. A bad prediction only widens the search, so keep a non-learned fallback. ALEX loses its lead under heavy inserts and long scans.

[ALL] The one insight: tune the baseline first."""


def fill(slide, values):
    for idx, value in values.items():
        slide.placeholders[idx].text_frame.text = value


def add_script(slide, script):
    frame = slide.notes_slide.notes_text_frame
    frame.text = frame.text.rstrip() + "\n" + script.strip("\n")


def build():
    if not os.path.exists(TEMPLATE):
        sys.exit("missing %s: copy the presentation template from Canvas (Files) into the repository root"
                 % os.path.basename(TEMPLATE))
    F.style()
    os.makedirs(FIG, exist_ok=True)
    pics = {name: os.path.join(FIG, "final_%s.png" % name) for name in ("approach", "main")}
    F.approach(pics["approach"])    # 4.60 x 2.85 in, the size of box 3
    F.main_plot(pics["main"])       # 4.80 x 2.53 in, the size of box 5

    prs = Presentation(TEMPLATE)
    question, evidence = prs.slides[0], prs.slides[1]
    fill(question, QUESTION)
    question.placeholders[119].insert_picture(pics["approach"])
    add_script(question, NOTES_QUESTION)
    fill(evidence, EVIDENCE)
    evidence.placeholders[113].insert_picture(pics["main"])
    add_script(evidence, NOTES_EVIDENCE)
    prs.save(OUT)
    print("wrote", os.path.relpath(OUT, ROOT), "with", len(prs.slides), "slides")


if __name__ == "__main__":
    build()
