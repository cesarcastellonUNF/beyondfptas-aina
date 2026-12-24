# Anonymous evidence supplement: CAGE2 decoy-opening evaluation

This supplement contains the completed campaign supporting the manuscript's CybORG evaluation. It is a reviewer copy of existing evidence, prepared after the campaign. No new experimental campaign was executed in preparing this archive. It does not establish independent replication.

## Start here: check results without rerunning CybORG

Extract the archive and open a terminal in `CAGE2_Anonymous_Evidence/`.

1. Check package integrity (Python 3, standard library only):

   `python3 verify_manifest.py`

2. Reproduce the notebook's original static example (standard library only):

   `python3 scripts/reproduce_notebook_example.py`

   Expected: exact and notebook FPTAS both select u1/u2, cost 9, profit 0.5083224935478721 at budget 10 and epsilon 0.1. This notebook is provenance/illustration, not the corrected grouped CybORG planner.

3. Recompute derived tables, confidence intervals, threshold sensitivity and full-log consistency checks (Python 3 and SciPy):

   `python3 scripts/reproduce_analysis.py --out ../reviewer_analysis_output`

   Use a new/empty output directory outside this package. The command reads the archived observations and writes only to the chosen output directory. It checks all step/event records, reward decomposition, seed separation, plan feasibility, independently enumerated exact objectives, source hashes, and archived table values. It does not run the simulator. It streams the large trace; allow several minutes and sufficient memory for episode/plan records. If SciPy is unavailable, the archived results remain inspectable and integrity/notebook checks still work.

`analysis/reviewer_verification.json` records the checks executed when this anonymous supplement was prepared, together with the verification environment. Recomputing archived observations is not independent experimental reproduction.

## Evidence map

| Location | Contents / manuscript use |
|---|---|
| `raw/results_main/episodes.jsonl` and `episodes.csv` | Per-episode outcomes, phases, seeds and reward components |
| `raw/results_main/steps.jsonl` | Complete canonical per-step trace |
| `raw/results_main/events.jsonl` | Detection/response/remediation event observations and censoring |
| `raw/results_main/plans.jsonl` | Candidate values, selected plans, budgets, exact objectives and timing |
| `raw/results_main/calibration-*.json` | Ten separate reactive-calibration host-loss summaries |
| `raw/results_main/compatibility_probe.json` | Initial-state deployment probes and resulting catalog |
| `source/` | Exact recorded evaluator/planner/analyzer/tests and historical validation output |
| `configuration/` | Run protocol, screen criteria, recorded environment, reconstructed invocation |
| `analysis/detailed_results.csv` | Main outcome comparisons and five-repetition confidence intervals |
| `analysis/method_comparisons.csv` | Direct method reward contrasts and ordered-opening identity |
| `analysis/acceptance_sensitivity.csv` | Existing-outcome reclassification over the threshold grid |
| `analysis/selection_timing.csv` | Selection timing; excludes separate exact verification |
| `notebook/` | Metadata-sanitized original illustrative notebook |
| `simulator_snapshot/` | Git-free source snapshot and verification of 355 recorded source files |
| `provenance/anonymization_log.json` | Exact scope of sanitization and original/reviewer file hashes |
| `manifest.json` / `SHA256SUMS` | Integrity of the reviewer payload |

## Campaign design and interpretation

The common logs contain 18,400 episodes: 400 reactive-only calibration episodes and 18,000 evaluation episodes. Evaluation uses five repetitions, two scripted attackers (B_lineAgent and RedMeanderAgent), budgets 4/8, nine arms, 100 episodes per cell and 100 turns per episode. There are 1,840,000 step records, 786,029 event records and 18,000 opening plans. Calibration episodes have no opening plan. All seeds and exact arm names are recorded in the protocol.

The frozen-calibration FPTAS policy is named `residual_fptas` in the files; `adaptive_fptas` is a separate policy. Confidence intervals use the five repetition-level paired mean differences, Student t with four degrees of freedom, rather than treating all adaptive episodes as independent repetitions. Equal initial seeds do not force identical attack paths after policies diverge.

The nominal screen requires mean reward gain >= 0, root-host-turn increase <= 0, observed response-delay increase <= 1 turn, all paired episode response means available, no increase in response-censored EVENT COUNTS, and no failed deployment. It is an exploratory descriptive screen, not a safety certificate/noninferiority test. Event counts can fall while censoring rates increase. The threshold sensitivity grid reclassifies existing outcomes; it is not sensitivity to q or host weights.

Root-host-turn exposure excludes User0 and is distinct from actual Red Impact attempts/successes. Those Impact outcomes and availability loss were zero in this campaign; the results do not establish Impact-prevention effectiveness. Calibration uses separate simulator-ground-truth loss records; the within-episode fallback uses observations. The approximation guarantee concerns the additive grouped surrogate, not operational security.

## Rerun the simulator campaign (optional, separate from log verification)

The snapshot retains the third-party simulator's source and license. Its Git internals, ownership and metadata have been removed for anonymous review; this does not change the 355 recorded runtime source files. The recorded source commit is `26ce1c1253fa9e2e73f25e6a7f2da32860c11257`. Git queries during a new run from the Git-free snapshot may return no commit: use recorded file hashes for correspondence.

From the package root:

```
mkdir ../cage2_snapshot
 tar -xzf simulator_snapshot/cage2-source-anonymous.tar.gz -C ../cage2_snapshot
export CAGE2_REPO="$(cd ../cage2_snapshot && pwd)"
CAGE2_REPO="$CAGE2_REPO" python3 -m unittest discover -s source -p test_validation.py -v
export CAGE2_OUTPUT="$(cd .. && pwd)/reviewer_new_campaign"
bash configuration/run_campaign.sh
```

Install simulator dependencies in an appropriate isolated environment first. See `configuration/environment_recorded.json` for actual recorded versions and the snapshot's requirements for simulator dependencies. `source/requirements.txt` is historical installation guidance, NOT an exact environment lock: notably it suggests NumPy 1.26.4, while the recorded campaign used NumPy 2.2.6. SciPy was absent on the experiment machine and was used separately for analysis. Full environment recreation is not guaranteed by these selected package versions. The original run took about 3.77 hours; runtime on another system may differ. Use a new output directory. The 13-test historical output is supplied; any new validation run should be reported separately.

The run script reconstructs the recorded command and makes q/epsilon explicit. No evaluator/planner source file has been modified for this supplement. Reviewer helper scripts reside in `scripts/`, outside the source directory whose Python files the evaluator hashes.

## Anonymization, provenance and limits

Numerical observations and evaluator/planner/analyzer/test source are byte-identical to the preserved evidence. Recorded repository paths in protocol copies use a neutral placeholder. Notebook account/execution metadata and simulator Git/owner metadata have been removed; notebook cell source and output content are retained. Notebook file hashes therefore differ from the original notebook hash cited for provenance in the manuscript. `provenance/anonymization_log.json` records both hashes. Published third-party credits and licenses are retained.

A redundant intermediate trace artifact and superseded author-facing assessments are omitted; the full canonical trace and all canonical calibration/evaluation records are retained. The original consolidation and this reviewer manifest were created after the campaign. They are integrity records, not signed original run timestamps or preregistration. The recorded environment is not a complete machine image, dependency lock or OS/hardware inventory.

The supplement contains a convenience verification of the manuscript comparator discussed in Section 6.4: for Meander C=4, uniform minus frozen calibration is +15.64 root-host-turns per episode, 95% CI [10.61,20.67]. The value +5.82 [0.08,11.56] instead compares uniform against reactive-only. This does not alter the raw results.

This archive provides evidence for the specified topology, catalog, fallback and scripted opponents. It does not establish large-scale solver superiority or deployment readiness. Access must be established through the conference's permitted anonymous supplementary-material route; possessing this archive alone does not make it accessible to reviewers.
