#!/usr/bin/env bash
# Build the final report: figures from the summary files, then LaTeX, then copy to report/final_report.pdf.
#   bash report/paper/build.sh
# Needs Python 3 with matplotlib and a LaTeX install with pdflatex (TeX Live or MiKTeX).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python}
command -v "$PY" >/dev/null || PY=python3
"$PY" make_figures.py
for pass in 1 2; do
  pdflatex -interaction=nonstopmode -halt-on-error main.tex >build.log 2>&1 || { tail -30 build.log; exit 1; }
done
if grep -E "Overfull|undefined" build.log; then echo "check the warnings above"; fi
cp main.pdf ../final_report.pdf
"$PY" - <<'EOF'
# Page check: Sections 1 to 9 must end by page 8, and the abstract must stay within 150 words.
import re
try:
    from pypdf import PdfReader
except ImportError:
    raise SystemExit("built report/final_report.pdf (install pypdf for the page check)")
pages = [p.extract_text() or "" for p in PdfReader("main.pdf").pages]
refs = next(i for i, t in enumerate(pages, 1) if t.lstrip().startswith("References"))
src = open("main.tex", encoding="utf8").read()
abstract = re.search(r"\\textbf\{Abstract\.\}(.*?)\\end\{minipage\}", src, re.S).group(1)
text = re.sub(r"\\[a-zA-Z]+|[{}$]", " ", abstract.replace(r"\lb", "lowerbound"))
words = sum(1 for w in text.split() if re.search(r"[A-Za-z0-9]", w))
print(f"built report/final_report.pdf: {len(pages)} pages, body ends on page {refs - 1}, abstract {words} words")
assert refs - 1 <= 8, "the body is longer than 8 pages"
assert words <= 150, "the abstract is longer than 150 words"
EOF
