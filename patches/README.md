# Step 4 patch log (historical)

The three UC-005 changes below were applied **in place** to
`examples/use_case_5_ml_analysis.py` during the original Step 4 work. Only the
first one was additionally stored as a patch file.

| # | Target | Issue | Fix | Status |
|---|--------|-------|-----|--------|
| 1 | `examples/use_case_5_ml_analysis.py` | `TypeError` joining a `PosixPath` into a subprocess argv | cast with `str(negative_file)` | superseded by BUG-S |
| 2 | `examples/use_case_5_ml_analysis.py` | variable-length feature vectors broke `np.array` | pad vectors to a common length | superseded by BUG-S |
| 3 | `examples/use_case_5_ml_analysis.py` | header-based labelling ("look for `+1`") | position-based labels (first 76 positive) | superseded by BUG-S |

> `patches/fix_uc005_path_issue.patch` was removed on 2026-10-12. It was not a
> well-formed patch (no trailing newline, `git apply --check` -> "corrupt
> patch at line 11") *and* it no longer applies, because the k-mer feature /
> labelling path it edits was rewritten under BUG-S (`b28fb41`).

## Issues from this log that are now resolved

- **UC-005 fundamental design issue** — RESOLVED (`b28fb41`, BUG-S).
  The ML tools no longer feed a single file to `kmer-psp.py`. Features are fixed-length k-mer frequencies
  (84 dims: k = 1..3 over A/C/G/U) and labels come from the positive/negative
  files. Real data: AUC 0.35 → 0.78 (`scripts/ml_analysis.py`), 0.85
  (`use_case_5`), 0.97 (MCP `analyze_sequences_ml`).
- **UC-004 missing system dependencies** — RESOLVED (2026-10-11).
  `librsvg2-bin` + `imagemagick` installed (plus `pkg-config` /
  `libfreetype6-dev` and an ImageMagick EPS coder policy change);
  `use_case_4_visualization.py` now emits `prf.png` **and** `rss.png`.
- **UC-003 low detection rates** — NOT a scanner bug. The original note came
  from an under-trained model. With the full default pipeline
  (`results/pipeline_full/`, max-iter 300 x 2 folds + refine) scanning finds
  63/76 sequences at threshold 0.8 (mean existence probability 0.889).
