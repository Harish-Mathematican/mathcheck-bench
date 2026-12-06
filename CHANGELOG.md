# Changelog

## 0.2.0 (unreleased)

- **Metrics**: coverage, sensitivity, specificity, false accept/reject rates, balanced accuracy,
  MCC, macro category accuracy and runtime. Crashes and timeouts are kept out of the confusion
  matrix and reported as coverage.
- Per-case timeout (`--timeout`, default 10 s), reported separately from crashes.
- Exact McNemar test for paired checker comparison.
- Reproducibility: environment report (package versions, suite sha256), `--format json` with every
  verdict and timing, and `bench-requirements.txt` pinning the checker versions used in the README.
- `blind` and `agreement` commands for second-annotator checks (Cohen's kappa).
- Label audit: removed 4 context-dependent cases (frac-019, ang-016, text-013, expr-013); added
  optional `tags` (`approximation`, `domain`, `unit-dropped`). Suite is now 298 cases.
- README states results as challenge-suite results and notes that Math-Verify strips units by design.
- Draft schema for context-aware cases in `docs/schema-v0.3.md`.

## 0.1.0 (2026-12-06)

- 302 hand-labeled answer pairs across 15 categories (28% "not equivalent").
- Adapters for Math-Verify, SymPy (Lark LaTeX parser) and a string-normalizer baseline.
- `mathcheck-bench run` CLI with per-category scores, false accepts vs false rejects,
  crash counts, `--failures`, and `--format markdown`.
