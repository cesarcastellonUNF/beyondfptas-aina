# Complete canonical evidence archive

The six binary files in `archive_parts/` concatenate in filename order to the original `CAGE2_Anonymous_Reviewer_Evidence.zip` (42,843,201 bytes).

SHA256: `4f6e04ec677efd4a6906368f9711ba439438d41005cfaa7d4ccd45469fff8235`.

Run `python tools/prepare_evidence.py` from the repository root. It assembles the ZIP, verifies this checksum, then restores absent files into `campaign/` without overwriting modified files. The expanded large files and local reassembled ZIP are ignored by Git. Every archive member is preserved; the split only changes its storage representation. Parts are at most 8 MiB to permit reliable connector uploads.

The original archive includes evaluator/planner source, all calibration/evaluation logs, notebook, recorded environment, simulator snapshot, manifests and provenance. Small canonical files are also checked in under `campaign/` for browsing. The canonical package manifest checks the full restored directory.
