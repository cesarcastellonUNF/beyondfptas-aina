#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if ! kpsewhich llncs.cls >/dev/null 2>&1; then
  echo 'Missing llncs.cls: install the official LNCS template files in the TeX search path.' >&2
  exit 1
fi
latexmk -pdf -interaction=nonstopmode -halt-on-error AINA_v1.tex
