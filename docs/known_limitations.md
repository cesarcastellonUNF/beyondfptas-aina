# Scope and reproducibility limits

* The full recorded campaign has not been freshly repeated during repository assembly. Archive verification and small functional runs support distinct claims.
* The original environment records Python 3.10.12, NumPy 2.2.6 and PyYAML 5.4.1, but lacks a complete machine image/transitive dependency lock. Current compatibility checks use Python 3.12.16 and PyYAML 6.0.3.
* `campaign/source/requirements.txt` is historical guidance, not an exact lock. Use `environment/` for the separately tested repository workflows.
* The two originally referenced manuscript PNGs were unavailable. New editable replacements are supplied and explicitly identified; no original image provenance is claimed.
* `llncs.cls` was not supplied or installed, and the verification host lacks a usable `pdflatex` format. A complete TeX installation and official template files are required; a successful paper build is not claimed.
* Project-owned software is GPL-3.0-or-later; separate research materials and third-party licenses have their own scope, described in `LICENSING.md`.
* This package establishes correspondence with preserved observations. Repository visibility and access are separate from numerical reproducibility.
* One scenario, two scripted attackers, seven manual bundle alternatives, a custom fallback, two caps and five blocks limit generalization. The campaign does not isolate decoy effects from displaced reactive actions.
* No Impact actions or availability loss were observed. Identical frozen FPTAS/exact/greedy outcomes preclude an optimizer-specific advantage claim.
* Preserved manifests establish byte correspondence, not preregistration, original timestamp authentication or independent experimental replication.
