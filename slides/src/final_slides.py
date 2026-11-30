"""Builds the final presentation, slides/Group01_Final.pptx, from the course template.

    python slides/src/final_slides.py

Slides 2 and 3 are the two template slides (CIS4930_Final_Presentation_Template.pptx in the repository root) with
their boxes filled in. No box is moved, resized, or restyled. Slide 1 is one extra slide that shows the general
approach as a picture, drawn in the fonts and colors of the template. The figures come from report/final_figures.py,
which reads the result summaries in report/figures/.
"""
import copy
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "report"))
import final_figures as F  # noqa: E402

TEMPLATE = os.path.join(ROOT, "CIS4930_Final_Presentation_Template.pptx")
FIG = os.path.join(ROOT, "slides", "figures")
OUT = os.path.join(ROOT, "slides", "Group01_Final.pptx")
NAVY, RUST, TEAL, INK, GRAY, FAINT, RULE = "1C3557", "B5431F", "2E8A80", "1F2937", "6B7280", "9AA0A6", "C9CED6"
X = F.X
TITLE = "Do Learned Indexes Still Win on Modern Hardware?"
TEAM = "Tuan Khang Phan, Riyon Praveen, Vishakha Tiwari, Sevara Badriddinova"

# Template slide 1, "the question". Keys are the placeholder ids of the layout.
QUESTION = {
    101: TITLE,
    102: TEAM,
    105: "01",
    106: "DATABASES",
    108: "learned model",
    # 1 The decision
    112: "A database must find where a key lies in a large sorted array. Today a B+tree or a binary search decides. "
         "Each wrong step is a cache miss, about 100 ns from DRAM.",
    # 2 Beat what, exactly?
    115: "Default: std::lower_bound. Strongest non-ML baseline: the Eytzinger layout with prefetch (Khuong and Morin), "
         "the best of five tuned searches. The B+tree gets the same six-size sweep as each learned index. Upper bound: "
         "an oracle that is given the position reads one key in 12 to 13 ns.",
    # 3 Our approach (text under the diagram)
    120: "RMI, PGM-index, RadixSpline, and ALEX. Input: a 64-bit key. Label: its position in the array, so labels are "
         "free. One build per size, five or six sizes per index. The build records the largest error.",
    # 4 Setup
    123: "AMD Ryzen AI 7 350, one pinned core. Four SOSD datasets of 200M keys, and synthetic keys. Held out: Intel "
         "and Apple M6 laptops, inserts, range scans. 2M lookups, 1 warm-up pass, median of 3 trials.",
    # Our claim
    126: f"Against the best tuned search, a learned index is 1.2 to 1.9{X} faster on 3 of 4 datasets, because it waits "
         "for fewer DRAM fills.",
    # Equal budget strip
    131: "same 2M queries, 3 trials",
    133: "same laptop, same pinned core",
    135: "n/a: no API, no GPU",
    137: "same size sweep as ours",
}

# Template slide 2, "the evidence".
EVIDENCE = {
    114: f"1.2 to 1.9{X} faster than the best tuned search on 3 of 4 datasets, 0.83{X} on fb.",
    115: "Median of 3 trials per method, spread 1.01 to 1.23 (fb up to 1.86). Every method gets the same keys, 2M "
         "queries, flags, and size sweep. Held out: two laptops, inserts, range scans.",
    # 6 Why it works
    118: "Counters at 100M keys: a learned lookup waits for 2 to 6 dependent DRAM fills, a B+tree for 8 to 10. "
         f"Ablation: a 60{X} smaller RMI needs 32.9 fills, not 6.2, and 437 ns, not 174.",
    # 7 Where it fails, and transfer
    121: f"Worst input: fb. Twenty outlier keys of 200M flatten the RMI root. Without them it is 3.2{X} faster. Up to "
         f"1M keys a tuned search wins by 1.1 to 3.6{X}. Unseen CPUs: the lead over binary search holds on Intel "
         f"(7.6{X}) and Apple M6 (9.0{X}), but lognormal keys on the M6 only tie.",
    # 8 Cost and deployment
    124: "N* = 0.03 to 0.28 lookups per key against a B+tree, and never on fb against Eytzinger. It would run on "
         "read-only sorted files of an LSM store. A wrong prediction only widens the search.",
    # The one insight
    127: "Compare with a tuned search, not the default, and check the data first: 20 outlier keys of 200M decided "
         "the result on fb.",
    # Claim ladder strip
    132: "yes: 4 datasets, 3 CPUs",
    134: "yes on 3 of 4: box 5",
    136: "yes: counters, box 6",
    138: "yes: fb outliers, box 7",
    140: "yes: N* below 0.3, box 8",
}

NOTES_OVERVIEW = """TALK SCRIPT, OPENING SLIDE (about 40 seconds)

- Good afternoon. We are Group 1, and our project asks whether learned indexes still win on modern hardware.
- A database must find a key in a sorted array. A B+tree (B plus tree) follows pointers from the root to a leaf, and each level is a memory read that depends on the one before it.
- A learned index replaces the tree with a model. The model predicts the position of the key, and a short search around the prediction finds it.
- We compare four learned indexes with five tuned searches and an oracle, on four real datasets and three laptops."""

NOTES_QUESTION = """
- Box 1, the decision. On data far larger than the cache, every wrong step of a search is a memory access of about 100 nanoseconds. The decision is which structure chooses where to look.
- Box 2, the baseline. Most earlier work compares against std::lower_bound (S-T-D lower bound). We compare against the best of five tuned searches, which is the Eytzinger (EYE-tsing-er) layout. The oracle is given the answer and is the upper bound.
- Box 3, our approach. The picture shows one lookup: the key enters the model, the model predicts a position, and the index searches a window whose size is the largest error recorded at build time. The labels are the positions themselves, so training data is free.
- Box 4, the setup. All numbers are medians of 3 trials on one pinned core. The Intel and Apple laptops, the inserts, and the range scans are held out.
- Our claim. Against the best tuned search, a learned index is 1.2 to 1.9 times faster on three of four datasets, because each lookup waits for fewer memory fills.
- The budget strip. Every method receives the same queries, the same machine, and the same size sweep. No tokens or dollars are involved."""

NOTES_EVIDENCE = """
- Box 5, is it better? The plot shows the default, the best tuned search, our best learned index, and the oracle on each dataset. Against the default the lead is 2.3 to 5.4 times. Against the tuned search it is 1.2 to 1.9 times, and on the fb dataset the learned index is slower.
- Box 6, why it works. Hardware counters show that a learned lookup waits for 2 to 6 dependent DRAM (DEE-ram) fills, whereas a B+tree waits for 8 to 10. In the ablation, a smaller and less accurate model needs 33 fills instead of 6, and latency rises from 174 to 437 nanoseconds.
- Box 7, where it fails. On fb, twenty outlier keys out of 200 million flatten the root model of the RMI (R-M-I). Removing them makes it 3.2 times faster. A tuned search also wins while the data fits in cache. On two laptops that the method never saw, the lead over binary search holds, but lognormal (log-normal) keys on the Apple M6 only tie.
- Box 8, cost and deployment. Against a B+tree, the build is repaid after 0.03 to 0.28 lookups per key. The index would serve read-only sorted files, and a wrong prediction only widens the search, so the answer stays correct.
- The one insight. Compare with a tuned search rather than the default, and inspect the data first, because 20 keys decided the result on one dataset.
- The claim ladder. We reach rung 4, and each rung points to the box that holds its evidence. Thank you. We welcome your questions."""


def fill(slide, values):
    for idx, value in values.items():
        slide.placeholders[idx].text_frame.text = value


def add_script(slide, script):
    frame = slide.notes_slide.notes_text_frame
    frame.text = frame.text.rstrip() + "\n" + script.strip("\n")


def text(slide, x, y, w, h, s, size=14, bold=False, color=INK, font="Arial", spc=None):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    run = frame.paragraphs[0].add_run()
    run.text = s
    run.font.name, run.font.size, run.font.bold = font, Pt(size), bold
    run.font.color.rgb = RGBColor.from_string(color)
    if spc:
        run._r.get_or_add_rPr().set("spc", str(spc))
    return shape


def caps(slide, x, y, w, s):
    return text(slide, x, y, w, 0.22, s, size=10, color=GRAY, font="Courier New", spc=150)


def rule(slide, y):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.45), Inches(y), Inches(12.88), Inches(y))
    line.line.color.rgb = RGBColor.from_string(RULE)
    line.line.width = Pt(0.75)


def overview(prs, picture):
    """The extra opening slide: the general approach as one picture, on the grid of the template slides."""
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name("DEFAULT"))
    for shape in list(s.placeholders):
        shape._element.getparent().remove(shape._element)
    caps(s, 0.45, 0.26, 8.9, "CIS 4930 / 6930  ML FOR COMPUTER SYSTEMS  FINAL PRESENTATION  THE APPROACH")
    text(s, 0.45, 0.60, 8.95, 0.45, TITLE, size=22, bold=True, color=NAVY)
    text(s, 0.45, 1.22, 8.95, 0.32, "A learned index replaces the search tree with a model of where the keys are.")
    caps(s, 9.65, 0.50, 1.0, "GROUP")
    text(s, 9.65, 0.70, 1.05, 0.42, "01", size=22, bold=True, color=RUST)
    caps(s, 10.85, 0.50, 2.03, "LAYER OF THE STACK")
    text(s, 10.85, 0.72, 2.03, 0.40, "DATABASES", size=16, bold=True, color=TEAL)
    caps(s, 9.65, 1.20, 1.0, "TYPE")
    text(s, 10.85, 1.15, 2.03, 0.32, "learned model", size=14, bold=True, color=INK)
    rule(s, 1.64)
    s.shapes.add_picture(picture, Inches(0.45), Inches(1.80), width=Inches(12.43))
    rule(s, 6.50)
    caps(s, 0.45, 6.62, 1.45, "THE STUDY")
    text(s, 0.45, 6.84, 1.45, 0.22, "what we compared", size=10, color=GRAY)
    items = (("model", "Learned indexes", "RMI, PGM, RadixSpline, ALEX"),
             ("search", "Non-learned", "5 tuned searches and an oracle"),
             ("data", "Data", "4 SOSD datasets of 200M keys"), ("hardware", "Hardware", "AMD, Intel, and Apple M6 laptops"))
    for i, (icon, label, value) in enumerate(items):
        x = 1.95 + i * 2.76
        png = os.path.join(FIG, "final_icon_%s.png" % icon)
        F.save_icon(icon, "#" + TEAL, png)
        s.shapes.add_picture(png, Inches(x), Inches(6.60), width=Inches(0.22))
        text(s, x + 0.30, 6.60, 2.34, 0.24, label, size=11, bold=True, color=NAVY)
        text(s, x, 6.85, 2.64, 0.33, value, size=12)
    notes = s.notes_slide
    if notes.notes_text_frame is None:  # the notes master of the template has no body box to inherit: copy one
        body = prs.slides[0].notes_slide.notes_placeholder._element
        notes.shapes._spTree.append(copy.deepcopy(body))
    notes.notes_text_frame.text = NOTES_OVERVIEW
    ids = prs.slides._sldIdLst  # move the new slide to the front
    last = ids[-1]
    ids.remove(last)
    ids.insert(0, last)


def build():
    if not os.path.exists(TEMPLATE):
        sys.exit("missing %s: copy the presentation template from Canvas (Files) into the repository root"
                 % os.path.basename(TEMPLATE))
    F.style()
    os.makedirs(FIG, exist_ok=True)
    pics = {name: os.path.join(FIG, "final_%s.png" % name) for name in ("architecture", "approach", "main")}
    F.architecture(pics["architecture"])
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
    overview(prs, pics["architecture"])
    prs.save(OUT)
    print("wrote", os.path.relpath(OUT, ROOT), "with", len(prs.slides), "slides")


if __name__ == "__main__":
    build()
