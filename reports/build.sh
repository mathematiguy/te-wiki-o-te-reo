#!/bin/bash
# Render one report to a PDF beside it (`make reports` runs this in the LaTeX container,
# containers/latex.Dockerfile). LuaLaTeX, so UTF-8 text (macrons) works. A report that loads pmnumbers
# (traceable numbers, reports/values.py) takes three steps: LuaLaTeX writes the inline Python out, PythonTeX
# runs it (always: outputs/ can change under an unchanged .tex), latexmk finishes.
#   bash reports/build.sh reports/themes/te-ara-tsne.tex
set -euo pipefail
cd "$(dirname "$1")"
base=$(basename "$1" .tex)
errors() { grep -A3 -m5 '^[^ ]*:[0-9]*:' "$base.log" >&2; exit 1; }
LATEX=(-interaction=nonstopmode -halt-on-error -file-line-error)
if grep -q '\\usepackage{pmnumbers}' "$base.tex"; then
    lualatex "${LATEX[@]}" "$base.tex" > /dev/null || errors
    # (PythonTeX reports errors in the inline code but exits 0: fail on them)
    pythontex --rerun=always "$base" > "$base.pytxlog" 2>&1 || true
    grep -q " - 0 error(s)" "$base.pytxlog" || { cat "$base.pytxlog" >&2; exit 1; }
    rm -f "$base.pytxlog"
fi
latexmk -lualatex "${LATEX[@]}" "$base.tex" > /dev/null || errors
latexmk -lualatex -c "$base.tex" > /dev/null
rm -rf "pythontex-files-$base" "$base.pytxcode"
