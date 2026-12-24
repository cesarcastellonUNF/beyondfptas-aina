#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
paper_source="${1:-AINA_v1.tex}"
if [ ! -f "$paper_source" ]; then
  echo "Missing paper source: $paper_source" >&2
  exit 1
fi
if ! kpsewhich llncs.cls >/dev/null 2>&1; then
  echo 'Missing llncs.cls: install the official LNCS template files in the TeX search path.' >&2
  exit 1
fi
latexmk -pdf -interaction=nonstopmode -halt-on-error "$paper_source"
