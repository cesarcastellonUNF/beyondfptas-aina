# Reproduction guide

Run all commands from the repository root unless a subshell explicitly changes directory. Commands use Python 3.12 and write new outputs under `outputs/`. Do not place generated files inside `campaign/`: its manifest describes the original package exactly. Use `python -B` to avoid bytecode files there.

## 1. Integrity and illustrative FPTAS example

These commands require the standard library only:

```bash
python3 tools/prepare_evidence.py
python3 -B campaign/verify_manifest.py
python3 -B campaign/scripts/reproduce_notebook_example.py
```

Expected: 54 payload files checked, no failures or unlisted files. The manifest and checksum-list files are additional to those 54. The notebook example selects `u1/u2`, cost 9, profit `0.5083224935478721`, at budget 10 and epsilon 0.1. This example is an ordinary static selection problem; it is not the grouped campaign implementation.

The six parts under `evidence/archive_parts/` reconstruct the original evidence ZIP. Expected SHA256: `4f6e04ec677efd4a6906368f9711ba439438d41005cfaa7d4ccd45469fff8235`. The archive is retained unchanged. Existing files that differ from its payload cause setup to stop rather than overwrite edits.

## 2. AINA analyses and complete archived-log audit

```bash
python3 -m venv .venv-analysis
source .venv-analysis/bin/activate
python -m pip install -r environment/analysis_requirements.txt
python -B -m unittest discover -s tests -v
python -B aina_analysis/reproduce_submission.py --out outputs/submission
python -B aina_analysis/verify_claims.py --out outputs/claims
python -B campaign/scripts/reproduce_analysis.py --out outputs/full_audit
```

The AINA command generates:

| Output | Meaning |
| --- | --- |
| `main_results.csv` | Reward, exposure and observed response-delay contrasts with pointwise intervals |
| `budget_comparisons.csv` | Paired cap-eight minus cap-four contrasts; descriptive mean dominance |
| `response_rates.csv` | Missing response counts, denominators, rates and count/rate differences |
| `reward_components.csv` | Confidentiality, availability and action accounting |
| `reward_reweighting.csv` | Fixed-trajectory mean scores at weights 0, 0.5, 1 and 2 |
| `paired_block_differences.csv` | Five block values underlying each main interval |
| `verification.json` | Input hashes, numerical checks, analysis environment and pooled-rate rounding comparison |

The full audit checks 1,840,000 step records, 786,029 events, 18,000 plans, 18,400 episodes, calibration seed separation, feasibility, independently enumerated exact objectives, and source hashes. It compares generated tables with the archive. Allow several minutes. None of these commands executes the simulator.

`verify_claims.py` separately recomputes all 180 cell summaries and all 1,152 threshold-grid rows from episode records, checks the four frozen screen ranges, compares every episode-summary field for the calibrated selectors, reconstructs frozen calibration values and adaptive updates, and checks all 355 recorded simulator source hashes. It writes `screen_repetitions.csv`, `screen_sensitivity.csv`, `screen_summary.csv`, `selector_equivalence.csv`, and `claims_verification.json` to the chosen output directory. Method identifiers are excluded from episode-outcome equality; execution timings and per-step trajectories are outside that equality check.

## 3. Simulator compatibility tests and engineering smoke run

Use a separate environment because the tested simulator environment uses NumPy 2.2.6, while the analysis environment was tested with NumPy 2.3.5:

```bash
python3 -m venv .venv-simulator
source .venv-simulator/bin/activate
python -m pip install -r environment/simulator_tested_freeze.txt
python tools/prepare_simulator.py
export CAGE2_REPO="$PWD/outputs/simulator"
python -B -m unittest discover -s campaign/source -p test_validation.py -v
PYTHONHASHSEED=0 python tools/run_simulation.py \
  --repo "$CAGE2_REPO" --out "$PWD/outputs/smoke_campaign" \
  --episodes 2 --calibration 4 --repeats 1 --steps 20 --budgets 4 8 \
  --trace --seed 730001 --q 0.4 --epsilon 0.1 \
  --label repository-functional-smoke
```

Expected: 13 tests, including simulator integration, pass. The smoke run has 8 calibration and 72 evaluation episodes, 1,600 step records. It checks that the entire pipeline executes for both attackers, both caps, and all nine arms. Its small sample/horizon is not evidence for the paper's conclusions. Gym emits its upstream maintenance/NumPy warning in this environment; do not replace it with Gymnasium or patch recorded code when checking correspondence.

The freeze file records every package from the clean compatibility environment. `environment/simulator_requirements.txt` separately lists the top-level dependencies used to create it. Neither file replaces the historically recorded campaign environment.

Without `CAGE2_REPO`, planner/event tests run but simulator integration is skipped. Report that distinction.

`tools/run_simulation.py` prevents Git from discovering the parent artifact repository when the simulator snapshot has no `.git` metadata. For the provided snapshot, a new protocol should therefore contain `git_commit: null` and `tracked_python_diff: null`; its 355 simulator source hashes establish correspondence. The original campaign's recorded simulator commit remains in the archived protocol. The preserved `configuration/run_campaign.sh` can also be used, but set `GIT_CEILING_DIRECTORIES` to the parent of `CAGE2_REPO` when running that script inside a Git checkout.

## 4. Fresh full campaign

With the simulator environment active and `CAGE2_REPO` set as above:

```bash
PYTHONHASHSEED=0 python tools/run_simulation.py \
  --repo "$CAGE2_REPO" --out "$PWD/outputs/new_campaign" \
  --episodes 100 --calibration 40 --repeats 5 --steps 100 --budgets 4 8 \
  --trace --seed 730001 --q 0.4 --epsilon 0.1 --label main-evaluation \
  --min-reward-gain 0 --max-exposure-increase 0 --max-response-delay 1
```

This launcher invokes the unchanged canonical evaluator with the full recorded parameters: five blocks, 100 evaluation episodes per cell, 40 calibration episodes per attacker/block, 100 turns, caps 4/8, seed 730001, q=0.4, epsilon=0.1. The archived full run took about 3.77 hours. A fresh run is not automatically expected to be byte-identical across Python/dependency versions. No fresh full run was conducted during assembly.

To analyze new run summaries, switch back to the analysis environment (`source .venv-analysis/bin/activate`) and run `python -B campaign/source/analyze.py outputs/new_campaign`. SciPy is an analysis dependency and is intentionally absent from the simulator-only environment. The AINA verification and canonical audit helpers deliberately assert the original campaign's counts/hashes and are intended for the preserved archive. They are not generic validators for arbitrary new experiments.

## 5. Figures and paper

`python tools/generate_diagrams.py` regenerates the two replacement PNGs using Graphviz `dot`. `python tools/generate_result_figures.py --results outputs/submission --out outputs/figures` creates standalone result plots after installing `environment/figures_requirements.txt`.

To compile the submitted paper, use a complete working TeX distribution (including the `pdflatex` format, `latexmk`, PGFPlots and the packages listed in the source), place the official LNCS template dependencies including `llncs.cls` in the TeX search path, then run `bash paper/build.sh`. The supplied TeX remains unchanged. The two reconstructed PNG filenames match its references; their provenance is in `paper/figures/README.md`. No official class file is redistributed here. No successful LNCS build is asserted by the recorded verification.

## Environment separation

The quick start uses Bash or a compatible shell. On systems where `python3` is unavailable, use the installed Python 3.12 executable. Each environment is isolated; activate the analysis environment for statistical calculations and the simulator environment for simulations. Python's `venv` support and Graphviz must be installed separately if absent. Python 3.12 is the tested interpreter; no cross-platform or cross-version reproducibility is asserted.
