# Implementation history

| Stage | Preserved artifact | Relationship to AINA v8.2 |
| --- | --- | --- |
| Static illustrative FPTAS | `campaign/notebook/BBAG_CODE_v1.ipynb` and numerical reproduction helper | Conceptual/implementation lineage; not final grouped planner |
| Preliminary CybORG opening | `lineage/cage2_predecision.py` | Earlier ordinary 0/1 prototype; preliminary runs must not be pooled with final campaign |
| Final grouped campaign | Four unchanged Python source files in `campaign/source/` | Source corresponding to recorded protocol hashes and final logs |
| Anonymous evidence preparation | Manifest, provenance, helper scripts and simulator source snapshot | Post-campaign packaging; does not add experiments |
| AINA repository assembly | `aina_analysis/`, `tools/`, `docs/`, `validation/` | New reproduction wrappers and documentation for the supplied AINA submission |

The notebook has account/execution metadata removed but retains cell source and outputs. The original unsanitized notebook hash is `83f58d00982a8fee3b66f29967b29252b67a38ba51b92dd1647ae7ed72cfdfd4`. The sanitized file's hash is in the canonical manifest. Account metadata does not establish authorship or redistribution rights.

The campaign applies a grouped additive surrogate and existing optimization ideas; the paper does not introduce a new FPTAS or establish optimizer-specific security gains. Solver guarantees concern the surrogate. Roy/Dasgupta citations remain research context, not evidence that their published code produced this campaign.

No reliable complete dated history of every preliminary artifact is available. Embedded archive timestamps are preserved as recorded provenance, without inferring missing experiment dates.
