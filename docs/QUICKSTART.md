# Quick start

This package supports three distinct checks. Run commands from a complete checkout using Python 3.12, Bash and Git (required by the launcher tests and simulator provenance calls). The analyses use local files only. Allow at least 3 GB of free space for extraction plus an analysis environment; fresh traced simulations require additional space.

## Obtain the fixed source

[Download the source ZIP for the cited revision](https://github.com/cesarcastellonUNF/beyondfptas-aina/archive/ef8b6263a07dd4512476dc49bfc59964a437de79.zip), extract its single top-level directory, and run the commands below from that directory.

Alternatively, use a Git checkout:

```bash
git clone https://github.com/cesarcastellonUNF/beyondfptas-aina.git
cd beyondfptas-aina
git checkout --detach ef8b6263a07dd4512476dc49bfc59964a437de79
```

GitHub's source ZIP contains the tracked files and differs from the custom export described in `docs/ARTIFACT.md`. It does not contain the custom `RELEASE_MANIFEST.json`. Both routes support the evidence-integrity and analysis commands below; creating a custom export additionally requires a Git checkout.

## A. Verify the archived experiment and reported numbers

```bash
python3 -m venv .venv-analysis
source .venv-analysis/bin/activate
python -m pip install -r environment/analysis_requirements.txt
python tools/prepare_evidence.py
python -B campaign/verify_manifest.py
python -B campaign/scripts/reproduce_notebook_example.py
python -B -m unittest discover -s tests -v
python -B aina_analysis/reproduce_submission.py --out outputs/submission
python -B aina_analysis/verify_claims.py --out outputs/claims
python -B campaign/scripts/reproduce_analysis.py --out outputs/full_audit
```

Expected: zero payload integrity failures, the notebook selection `u1/u2`, all verification tests passing, matching archived tables, and frozen screen counts 5/5, 5/5, 5/5, 2/5 (B-line cap 4/8, Meander cap 4/8). `selector_equivalence.csv` reports 2,000 identical episode summaries and ordered plans for each calibrated comparator. The pooled-rate calculation exposes the documented printed rounding difference. This workflow reads existing observations and does not execute CybORG.

## B. Run a small functional simulation

Follow [Section 3 of the reproduction guide](reproduction_guide.md#3-simulator-compatibility-tests-and-engineering-smoke-run). It creates a separate simulator environment, runs 13 functional tests, and executes 80 short episodes. This checks pipeline operation, not statistical replication of the paper.

## C. Repeat the full experimental campaign

Follow [Section 4 of the reproduction guide](reproduction_guide.md#4-fresh-full-campaign). The original campaign took approximately 3.77 hours; a different system may take longer. This full rerun was not performed while assembling this repository. Switch back to the analysis environment before processing new summaries.

Output directories must be new or empty. Choose a new `--out` path to repeat an analysis. Keep generated files outside `campaign/`, whose manifest describes the preserved evidence. If a check fails, retain its command, environment versions and error output; a partial run does not establish successful reproduction.
