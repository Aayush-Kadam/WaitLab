# Notebook guide

The package APIs are the reproducible source of truth. Suggested notebook sequence:

1. Benchmark and bifurcation: `BenchmarkModel`.
2. Retention decomposition: `retention.decompose` and `cutoff`.
3. Operator and spectrum: `WaitingResponseModel` and `spectral`.
4. Synthetic identification: `identification`.
5. Policy design: `policy`.

Run `python -m waitlab.reproduce` for the non-interactive, one-command pipeline.
