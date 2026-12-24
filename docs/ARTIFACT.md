# Versioned replication artifact

Artifact version **1.0.0-rc.1** targets the supplied **AINA v8.2** manuscript. Its metadata is in `release.json`, and software citation metadata is in `CITATION.cff`. The label denotes a release candidate, not venue acceptance or a completed public release.

The paper's fixed artifact revision is `ef8b6263a07dd4512476dc49bfc59964a437de79`; its reference record is in `artifact-reference.json` on the current branch. See `docs/PAPER_REFERENCE.md` for the availability and citation snippets. Subsequent documentation additions do not change the cited snapshot.

## Reader entry point

Use `docs/QUICKSTART.md` to verify archived results, then `docs/reproduction_guide.md` for a short simulation or a fresh full campaign. Python 3.12, Bash and Git are the tested command-line prerequisites; Graphviz and plotting packages are optional unless figures are being regenerated. Statistical and simulator dependencies use separate environments.

The package contains complete compressed evidence, the exact recorded campaign source, a preserved simulator snapshot, the illustrative notebook and historical prototype, and the AINA-specific analysis tools. The original manuscript and evidence are not rewritten. A full campaign was not freshly executed during artifact preparation.

## Source ZIP and custom export

| Format | Obtain it | Integrity checks |
| --- | --- | --- |
| GitHub source ZIP | [Download the cited source revision](https://github.com/cesarcastellonUNF/beyondfptas-aina/archive/ef8b6263a07dd4512476dc49bfc59964a437de79.zip), then extract the top-level directory | Run `tools/prepare_evidence.py` and `campaign/verify_manifest.py`; the fixed revision identifies its tracked source files |
| Custom export ZIP | Build it from a Git checkout with the commands below, or obtain a separately supplied export | Run `tools/verify_release.py` on the ZIP and check its matching `.sha256` sidecar |

GitHub's generated source ZIP has different packaging and directory names from the custom export. It has no embedded `RELEASE_MANIFEST.json`, and the custom export's checksum does not apply to it. The source ZIP's complete bytes may also depend on GitHub's packaging implementation; source-file identity and the canonical evidence checksum are the relevant correspondence checks. A custom export can be rebuilt from the fixed Git revision when its manifest-bearing format is needed. No GitHub Release asset is required to use the source ZIP and reproduce the archived analyses.

## Build a history-free export

Run from a Git checkout containing the fixed revision cited by the paper. Uncommitted changes are not included:

```bash
python3 tools/build_release.py --revision ef8b6263a07dd4512476dc49bfc59964a437de79 --out outputs/release-rc1
python3 tools/verify_release.py \
  --archive outputs/release-rc1/beyondfptas-aina-v8.2-1.0.0-rc.1.zip
```

The builder exports tracked file contents from the selected Git tree. It rejects known internal-note paths, output directories, virtual environments and unexpected entry types. The ZIP omits `.git`, development history, untracked files and expanded logs. Its six evidence parts reconstruct the original archive during setup.

The output directory contains:

* `beyondfptas-aina-v8.2-1.0.0-rc.1.zip` — the portable source/evidence snapshot.
* A `.sha256` sidecar — the hash of the complete ZIP.
* A `.manifest.json` sidecar — the same inventory embedded as `RELEASE_MANIFEST.json` inside the ZIP.

The manifest identifies the artifact version and source Git tree, with a byte count and SHA256 for every exported file. Fixed ZIP metadata makes exports of the same tree deterministic with the same Python/compression implementation. Checksums establish correspondence and detect changes; they are not publisher authentication or signed provenance.

## Verify and use an exported ZIP

Extract the single top-level directory and enter it. Its `tools/verify_release.py` can verify the original ZIP using the command above with the appropriate archive path. Then run the quick-start commands. Extracted evidence expands to roughly 2 GB; allow at least 3 GB for extraction and an analysis environment, with more space for fresh traces.

The exported directory has no Git history. Reproduction reads local files, but the unit tests and simulator evaluator still require the Git executable. The simulator launcher prevents an unrelated parent repository from supplying its Git identity.

The GPL-3.0-or-later grant covers project-owned software and reproduction documentation. Third-party software and separate manuscript/data/figure materials have the scope described in `LICENSING.md`. A history-free ZIP does not remove previous notes from the development repository's existing Git history.

## Cite a fixed version

Use the artifact version and the exact GitHub commit corresponding to its source tree, rather than relying on the changing `main` branch. `CITATION.cff` supplies the project name, authors from the manuscript, software version and repository URL. No DOI, published release or public access is asserted by that metadata.
