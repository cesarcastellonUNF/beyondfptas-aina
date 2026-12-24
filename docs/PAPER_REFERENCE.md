# Paper and artifact reference

The AINA v8.2 artifact is identified by this fixed source revision:

| Field | Value |
| --- | --- |
| Repository | https://github.com/cesarcastellonUNF/beyondfptas-aina |
| Artifact version | `1.0.0-rc.1` |
| Source revision | `ef8b6263a07dd4512476dc49bfc59964a437de79` |
| Source tree | `3b75d3c39cd183bda1b6f1aeba46fc6db3f45a41` |
| Citation key | `castellon2026artifact` |

[Open the fixed artifact revision](https://github.com/cesarcastellonUNF/beyondfptas-aina/tree/ef8b6263a07dd4512476dc49bfc59964a437de79). The version and revision are recorded in `artifact-reference.json`. No tag, GitHub Release or DOI is implied; the commit identifies the exact source/evidence snapshot. Later documentation changes on `main` do not alter that revision.

## LaTeX files

* `paper/AINA_v1.tex` is the preserved supplied manuscript.
* `paper/artifact_availability.tex` contains the paragraph alone.
* `paper/artifact_citation.tex` contains the manual bibliography entry alone.
* `CITATION.bib` supplies the equivalent BibTeX entry; the supplied manuscript itself uses a manual bibliography.

The artifact's software metadata is in `CITATION.cff`. The cited version is the recorded replication package, not a claim of venue acceptance or independent full-campaign replication.

Working manuscript drafts are maintained separately. This repository preserves the supplied manuscript and provides the availability and citation snippets for use in a working copy. The original can be built with `bash paper/build.sh` once its figure and official LNCS dependencies are available. No successful compilation is asserted by these source/reference checks.
