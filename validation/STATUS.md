# Verification status

Checks below were performed on 2026-12-23. They are separate from the historical validation files in `campaign/`.

| Check | Observed result | Record |
| --- | --- | --- |
| Canonical payload integrity | 54 payload files; zero failures/unlisted files | `evidence_integrity.json` |
| Static notebook example | Exact/FPTAS both choose u1/u2, cost 9, profit 0.5083224935478721 | `notebook_example.json` |
| Full archived-log reanalysis | All five generated table families match archived values, tolerance 1e-10 | `archive_verification.json` |
| Full trace consistency | 18,400 episodes, 1,840,000 steps, 786,029 events, 18,000 plans verified | `archive_integrity.json` |
| AINA-specific numerical checks | Main/budget contrasts, reward components, event rates and sensitivity reproduced | `submission/` |
| Statistical, claim-check and launcher tests | Nine tests passed in an isolated analysis environment | `analysis_tests.txt` |
| Recorded functional tests, including simulator integration | All 13 passed in a clean installed compatibility environment | `simulator_tests.txt` |
| Engineering smoke campaign | 8 calibration + 72 evaluation episodes; 20 turns; all nine arms, both attackers/caps; zero deployment failures | `smoke_summary.json`, `smoke_run.txt` |
| Submitted TeX preservation | SHA256 matches supplied AINA_v1.tex | `submission/verification.json` |
| Fresh local checkout | Original archive reassembled from six parts; manifest passed; all six AINA CSV outputs match | `clean_checkout_results.json` |
| Paper build | Blocked: official `llncs.cls` absent | `docs/known_limitations.md` |

Analysis used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0. Simulator compatibility tests and smoke run used Python 3.12.16, NumPy 2.2.6, PyYAML 6.0.3 and the dependencies listed in `environment/simulator_tested_freeze.txt`. This is a separately tested compatibility environment, not an exact reconstruction of the original Python 3.10.12 environment. The original campaign source was unchanged.

The full experimental campaign was **not** freshly rerun. A small functional smoke campaign does not reproduce its statistical findings. Numerical plots and replacement conceptual diagrams were generated and inspected; replacement diagrams are identified as new artifacts.

The supplied manuscript text is unchanged. Numerical verification records the pooled response-rate calculation alongside its printed value. Figure reconstruction provenance is documented in `paper/figures/README.md`; compilation dependencies are documented in the reproduction guide.

## Complete workflow verification

`reproduction/` records execution from a fresh local checkout with separate, newly installed analysis and simulator environments. The full archived-data audit and AINA numerical checks passed. Independent claim verification recomputed 180 cell summaries, all 1,152 screen-grid rows, 8,000 calibrated plan values and 2,000 adaptive update inputs; it checked 355 simulator source files and 76,890 successful logged deployments. All 2,000 episode summaries and ordered plans match each calibrated comparator, excluding only method identifiers from episode-summary equality.

The isolated simulator environment passed all 13 recorded tests, executed an 80-episode smoke campaign, and its output was analyzed successfully after switching to the analysis environment. The launcher prevents parent-repository Git metadata from being attributed to the Git-free snapshot: the smoke protocol records a null simulator commit, and all simulator/evaluator source hashes match the archived campaign. The full 18,400-episode campaign was not newly executed. See `reproduction/workflow_verification.json` and `reproduction/smoke_summary.json`.
