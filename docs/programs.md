# Programs and experiment flow

```mermaid
flowchart TD
  N["BBAG_CODE_v1.ipynb"] -. "implementation lineage" .-> H["cage2_predecision.py"]
  H -. "historical predecessor" .-> P["planning.py"]
  C["Protocol, seeds, q, epsilon"] --> E["evaluate.py"]
  S["Preserved CybORG snapshot"] --> E
  E --> K["Separate reactive calibration"]
  K --> W["Frozen host-loss weights"]
  W --> P
  P --> O["Ordered opening plan"]
  O --> R["Opening then shared reactive fallback"]
  E --> R
  R --> L["Episodes, steps, events, plans"]
  L --> A["audit_campaign.py and analyze.py"]
  L --> B["AINA reproduce_submission.py"]
  A --> V["Archived table and integrity checks"]
  B --> T["AINA tables and diagnostics"]
  L --> Q["verify_claims.py"]
  Q --> V
```

Dashed arrows describe historical lineage, not calls during the recorded campaign. `evaluate.py` imports the canonical `planning.py`; it never calls the notebook or historical prototype. Simulator files are not patched.

| Program | Role | Use for submitted results |
| --- | --- | --- |
| `campaign/notebook/BBAG_CODE_v1.ipynb` | Original illustrative static example and converter | Provenance only |
| `campaign/scripts/reproduce_notebook_example.py` | Reproduces notebook numerical example without plotting | Notebook check only |
| `lineage/cage2_predecision.py` | Preliminary ordinary 0/1 opening implementation | Historical only; logs are incomplete |
| `campaign/source/planning.py` | Grouped candidate pricing, FPTAS/exact/greedy/random selection, ordering and event tracker | Final planner and measurement implementation |
| `campaign/source/evaluate.py` | Simulator adapter, compatibility probes, calibration, policy execution, logging and summaries | Final experiment driver |
| `campaign/source/test_validation.py` | Planner, event and simulator integration tests | Functional validation |
| `campaign/source/analyze.py` | Repetition aggregation and descriptive threshold sensitivity | Recorded campaign analysis |
| `campaign/scripts/audit_campaign.py` | Full trace checks, exact-plan verification and derived tables | Archive audit |
| `campaign/scripts/reproduce_analysis.py` | Runs audit/aggregation and compares archived tables | Archive reproduction entry point |
| `aina_analysis/reproduce_submission.py` | Derives AINA contrasts, budget comparison, accounting and pooled response diagnostics | Submission-specific reproduction |
| `aina_analysis/verify_claims.py` | Independently verifies screens, selector outcomes, calibration, adaptive inputs and source hashes | Archived claim verification |
| `tools/prepare_evidence.py` | Reassembles/checks archive and restores canonical payload | Setup |
| `tools/prepare_simulator.py` | Checks and extracts preserved third-party simulator | Fresh-run setup |
| `tools/run_simulation.py` | Launches unchanged evaluator with isolated simulator Git metadata | Smoke/full simulation entry point |

The graph shows the frozen-calibration path. Adaptive FPTAS starts from unit values and updates values between evaluation episodes; it does not use the separate calibration estimates. Random, nominal and uniform policies differ in selection or valuation. All arms use the same observation-based reactive fallback after opening.

## Valuation inputs

| Arm family | Values entering `price_bundles` | Timing |
| --- | --- | --- |
| Frozen FPTAS, exact, greedy value/density | Mean host losses from 40 separate reactive calibration episodes | Fixed for the attacker/repetition |
| Adaptive FPTAS | Unit values initially, then cumulative mean host losses from prior episodes of that arm | Updated after each episode; reset for each cap/repetition/attacker |
| Nominal FPTAS | Scenario confidentiality plus availability asset values | Fixed |
| Uniform FPTAS | One for every host | Fixed |
| Random | Calibration scores are logged, but selection uses a random feasible order and permits zero-profit bundles | Seeded per episode |
| Reactive | No opening | Shared fallback for the full horizon |

Calibration and adaptive updates use simulator reward-breakdown host losses; within-episode reactive decisions use ordinary wrapper observations. `audit_campaign.py` reads episodes, steps, events and plans. `analyze.py` consumes the evaluator's `summary.csv`. `verify_claims.py` independently reconstructs summaries and screen classifications from episodes and verifies logged plan values.
