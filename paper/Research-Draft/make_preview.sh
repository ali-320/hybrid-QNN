#!/usr/bin/env bash
# Build a PDF preview of main.tex without a system TeX Live install.
#
# Requires: .venv created with `uv venv .venv` (see CHANGES.md); the Tectonic
# engine lives at .venv/bin/tectonic.
#
# references.bib is copied alongside the throwaway .build/ copy so Tectonic's
# built-in BibTeX pass can number the citations and emit the reference list;
# fontspec + Liberation Serif stands in for IEEEtran's Times (unavailable to
# XeTeX on this machine).  main.tex itself is never modified.
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p .build
cp main.tex .build/main.tex
cp references.bib .build/references.bib
rm -rf .build/figures && cp -r figures .build/figures

python3 - <<'PY'
s = open('.build/main.tex').read()
s = s.replace("\\begin{document}",
              "\\usepackage{fontspec}\\setmainfont{Liberation Serif}\n\\begin{document}", 1)
open('.build/main.tex', 'w').write(s)
PY

.venv/bin/tectonic -X compile .build/main.tex
cp .build/main.pdf main_preview.pdf
echo "wrote main_preview.pdf"
