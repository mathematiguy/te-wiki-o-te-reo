#!/bin/bash
# Render one report to a PDF beside it (`make reports` runs this in the LaTeX container,
# containers/latex.Dockerfile). LuaLaTeX, so UTF-8 text (macrons) works.
#   bash reports/build.sh reports/themes/te-ara-tsne.tex
set -euo pipefail
cd "$(dirname "$1")"
base=$(basename "$1" .tex)
errors() { grep -A3 -m5 '^[^ ]*:[0-9]*:' "$base.log" >&2; exit 1; }
LATEX=(-interaction=nonstopmode -halt-on-error -file-line-error)
latexmk -lualatex "${LATEX[@]}" "$base.tex" > /dev/null || errors
latexmk -lualatex -c "$base.tex" > /dev/null
