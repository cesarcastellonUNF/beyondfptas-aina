# Beyond Reward — AINA v8.2 replication repository

Artifact version: **1.0.0-rc.1** (release candidate).

The paper's [fixed artifact reference and citation](docs/PAPER_REFERENCE.md) identify revision `ef8b6263a07dd4512476dc49bfc59964a437de79`. A separate paper copy adds the repository link and reference while preserving the supplied manuscript.

Code and evidence for **Beyond Reward: Evaluating Security Outcomes in Autonomous Cyber Defense**. The authoritative supplied submission is [`paper/AINA_v1.tex`](paper/AINA_v1.tex). The package contains the recorded AINA campaign, its implementation lineage, and scripts for recomputing the reported results.

## Reproduce the submitted numbers

Use Python 3.12 (the new repository helpers require Python 3.11 or newer; simulator compatibility was checked on 3.12). From a complete checkout:

```bash
python3 -m venv .venv-analysis
source .venv-analysis/bin/activate
python -m pip install -r environment/analysis_requirements.txt
python tools/prepare_evidence.py
python -B campaign/verify_manifest.py
python -B campaign/scripts/reproduce_notebook_example.py
python -B aina_analysis/reproduce_submission.py --out outputs/submission
python -B aina_analysis/verify_claims.py --out outputs/claims
python -B campaign/scripts/reproduce_analysis.py --out outputs/full_audit
```

`prepare_evidence.py` joins six compressed parts into the original 42,843,201-byte evidence ZIP, verifies its SHA256, and restores the large logs into `campaign/`. Allow at least 3 GB free disk space for extraction and analysis, more for fresh runs. All evidence is included in the checkout; the analysis does not download data or require an access token. Generated files and expanded logs are ignored by Git. Re-running setup is safe; changed evidence is rejected. Analysis output directories must be new or empty.

The first analysis command derives AINA tables and diagnostics directly from the episode records. The full audit additionally streams every step/event and verifies plans, source hashes, exact objectives, and archived tables. These are reanalyses of observations, not fresh repetitions of the experimental campaign.

## What is included

| Path | Purpose |
| --- | --- |
| `paper/` | Unchanged submitted TeX and explicitly reconstructed missing diagrams |
| `campaign/source/` | Exact recorded grouped FPTAS planner, evaluator, analysis, and validation tests |
| `campaign/notebook/BBAG_CODE_v1.ipynb` | Metadata-sanitized illustrative original notebook |
| `lineage/cage2_predecision.py` | Earlier implementation; historical context, not the final evaluator |
| `campaign/configuration/` | Recorded environment, protocol, screen thresholds, full-run command |
| `campaign/raw/results_main/` | Small records in Git; complete logs restored during setup |
| `campaign/analysis/` | Archived campaign tables and audit reports |
| `campaign/simulator_snapshot/` | Preserved simulator source archive and source verification |
| `evidence/archive_parts/` | Losslessly split original evidence ZIP, including every canonical log |
| `aina_analysis/` | AINA-specific calculations and manuscript numerical expectations |
| `validation/` | Reports from repository assembly; separate from historical validation |
| `docs/` | Reproduction guide, program diagram, metrics, evidence map, limitations |

Start with [the quick start](docs/QUICKSTART.md), [the reproduction guide](docs/reproduction_guide.md), [program diagram](docs/programs.md), and [paper-to-evidence map](docs/paper_evidence_map.md). For a fresh simulator run, use the separate environment and commands in the guide.

## Results and interpretation

The archived campaign contains 400 calibration episodes and 18,000 evaluation records: nine arms, two attackers, two caps, five repetition blocks, 100 evaluation episodes per cell, and 100 turns per episode. Baseline records are duplicated across caps. Confidence intervals use five paired repetition means, not 500 independent episode differences.

| Attacker | Cap | Frozen-policy reward gain | Exposure change (host-turns) |
| --- | --- | --- | --- |
| B-line | 4 | +15.0106 | −32.890 |
| B-line | 8 | +14.7260 | −27.482 |
| Meander | 4 | +6.6196 | −9.820 |
| Meander | 8 | +9.1254 | +0.992 |

The Meander cap-eight exposure interval includes zero. Higher reward does not establish lower exposure. The calibrated FPTAS, exact, and two greedy selectors produced identical plans/outcomes at this scale. No actual Impact actions or availability loss were observed.

## Reproducibility status

See [`validation/STATUS.md`](validation/STATUS.md) for the checks actually executed. A small engineering smoke run is distinct from repeating the full 18,400-episode campaign. The original Python 3.10.12 environment is recorded but is not a complete dependency lock.

The calculated pooled missing-response rate difference for Meander at cap eight is 0.503439 percentage points (0.50 to two decimal places). The preserved TeX reports 0.51; the raw counts and calculated rates are available in `response_rates.csv`. No submitted manuscript text has been altered.

The two conceptual PNGs supplied here are caption-based reconstructions, with editable sources and explicit provenance in `paper/figures/README.md`. Building the paper requires official LNCS template files, including `llncs.cls`, which are not included. See [reproducibility limits](docs/known_limitations.md) and [software licensing and scope](LICENSING.md).

## Versioned artifact export

A history-free release-candidate ZIP can be built and verified using [the artifact guide](docs/ARTIFACT.md). It includes the complete compressed evidence and source files, an inventory of file checksums, and no `.git` directory or development history. The project-owned software uses GPL-3.0-or-later; third-party and separate research-material terms are described in `LICENSING.md`.
