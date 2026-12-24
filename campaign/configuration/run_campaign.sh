#!/usr/bin/env bash
set -eu
# Reconstructed from recorded protocol; no new campaign was run to build this supplement.
# Run from the package root. CAGE2_REPO must point to the extracted simulator snapshot.
: "${CAGE2_REPO:?Set CAGE2_REPO to the extracted cage-challenge-2 directory}"
: "${CAGE2_OUTPUT:?Set CAGE2_OUTPUT to a new or empty results directory}"
PYTHONHASHSEED=0 python3 source/evaluate.py \
  --repo "$CAGE2_REPO" --out "$CAGE2_OUTPUT" \
  --episodes 100 --calibration 40 --repeats 5 \
  --steps 100 --budgets 4 8 --trace --seed 730001 \
  --q 0.4 --epsilon 0.1 --label main-evaluation \
  --min-reward-gain 0 --max-exposure-increase 0 --max-response-delay 1
