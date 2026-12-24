# Paper-to-evidence map

The scope is the supplied `paper/AINA_v1.tex`. Labels below refer to that source.

| Manuscript item | Primary evidence | Reproduction |
| --- | --- | --- |
| Experimental design: 400 calibration / 18,000 evaluation | `raw/results_main/episodes.jsonl`, protocol and completion records | Full audit; AINA verification |
| `tab:main`, `fig:quadrant`: frozen minus baseline | Episode `reward` and `root_host_steps`; `analysis/detailed_results.csv` | `main_results.csv` and paired block CSV |
| RQ2: cap-eight minus cap-four, mean dominance | Seed-matched frozen episode records within each block | `budget_comparisons.csv` |
| Identical calibrated selector outcomes | Plans, episodes; archived `method_comparisons.csv` | `verify_claims.py`: all 2,000 ordered plans and episode summaries per comparator |
| Uniform minus frozen Meander cap four | Uniform/frozen paired exposure; summary records | AINA verification: 15.638 [10.6084,20.6676] |
| RQ3 and `fig:decomp`: Restore/action/confidentiality decomposition | Episode `restore_attempts`, component losses and reward | `reward_components.csv` |
| `tab:events`: conditional observed response delays | Episode observed response means; event records | `main_results.csv`; full event audit |
| `tab:events`: missing counts and event denominators | Episode `response_censored_events`, `compromise_events` | `response_rates.csv` |
| Screen pass counts and threshold ranges | Summary, screen criteria, `acceptance_sensitivity.csv` | `verify_claims.py` independently recomputes every screen/grid row; canonical analysis provides a second comparison |
| `fig:weights`: fixed-trajectory action-weight sensitivity | Meander cap-eight reward components | `reward_reweighting.csv` |
| Count–rate disagreement: Meander cap eight | Baseline 1089/22213, policy 1028/19016 | `response_rates.csv`: calculated change 0.503439 percentage points |
| No Impact / availability loss | Episode totals and per-step records | AINA verification; full audit |
| Deployment success and feasibility | Compatibility probe, plan queues, episode deployment records | Full audit |
| `fig:defense_framework`, `fig:evaluation_overview` | Conceptual descriptions and captions in the supplied source | Newly reconstructed diagrams, not recovered originals |

Evidence paths in the second column are relative to `campaign/`. The full archive includes raw step and event observations, so aggregate reanalysis can be checked against original recorded traces. Hashes establish correspondence to the preserved package; they are not signed timestamps or preregistration evidence.
