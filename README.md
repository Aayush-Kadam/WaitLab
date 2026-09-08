# WAITLAB

**A computational laboratory for strategic delay and endogenous composition in dynamic matching**

When agents remain unmatched, they change both market thickness and the composition of the future pool. WAITLAB turns that feedback into a reproducible research workflow:

**Theory -> Operator -> Simulation -> Synthetic identification -> Policy**

The project accompanies *Waiting for a Better Pool: Strategic Delay, Endogenous Composition, and Feedback Instability in Dynamic Matching*. The paper is the theoretical authority. WAITLAB implements exact displayed benchmark formulas where possible and clearly labels its replaceable finite-dimensional primitives.

> **Scientific scope:** every generated dataset, estimate, chart, bootstrap interval, and counterfactual is synthetic/computational. Nothing here is empirical validation.

![Closed-form benchmark showing best response and adjustment dynamics](artifacts/benchmark.png)

## What the exhibit demonstrates

- A marginal waiter can be a strategic substitute below an endogenous type cutoff and a complement above it.
- The benchmark develops a positive equilibrium pair only at the paper's fold threshold, with feasibility checked separately from algebraic roots.
- The numerical response operator distinguishes contraction, invertibility, a mode near +1, and full fold evidence.
- Randomized synthetic retention shocks recover a known local response matrix J with uncertainty diagnostics.
- Computational policies can restore a chosen stability margin without being described as welfare optimal.

## Reproduce

Python 3.10-3.12 is supported.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m waitlab.release_check
```

Launch the exhibit with:

```bash
python -m streamlit run app.py
```

The shorter computational reproduction command is `python -m waitlab.reproduce`. It writes deterministic artifacts to `artifacts/`.

## Paper-to-code map

| Paper object | Implementation | Status |
|---|---|---|
| Equations (6)-(9), (16)-(17) | `retention.py` | Exact frozen-value formulas plus validated cutoff |
| Equations (19)-(32) | `benchmark.py` | Exact scalar benchmark, feasibility, stability, welfare, charge |
| Equations (10)-(14) | `operator.py`, `spectral.py` | Finite-dimensional resolvents and explicit response specification |
| Equation (13) channels | `jacobian_decomposition` | Symmetric computational attribution; not uniquely implied by theory |
| Theorem 1 | `map_fold_diagnostics` | Numerical necessary-condition checklist, not a proof |
| Appendix D mapping | `identification.py` | Synthetic randomized-shock recovery only |
| Policy illustrations | `policy.py` | Declared-cost computational counterfactuals |

The detailed mapping is in [docs/PAPER_TO_CODE.md](docs/PAPER_TO_CODE.md), and numerical choices are in [docs/COMPUTATIONAL_SPECIFICATION.md](docs/COMPUTATIONAL_SPECIFICATION.md).

## Repository guide

- `src/waitlab/`: research engine, independent of Streamlit
- `tests/`: theorem regressions, boundaries, convergence, spectral diagnostics, recovery, and app smoke tests
- `notebooks/`: executable walkthrough
- `app.py`: five-tab professor-facing exhibit
- `artifacts/`: deterministic showcase outputs
- `docs/`: paper map, computational note, audit, reproduction, deployment, and outreach material

## Interpretation guardrails

- Equation (7) is frozen-value accounting, not the full equilibrium effect.
- Invertibility, contraction, instability, and fold evidence are different claims.
- A spectral radius above one does not establish a fold.
- Information has no unconditional welfare or stability sign.
- The scalar critical charge restores stability in its benchmark; it is not automatically welfare optimal.
- Equation (33) needs an application-specific generator and boundary conditions and is not fabricated here.

## Citation and license

Citation metadata are in `CITATION.cff`. Code is released under the MIT License. See `CONTRIBUTING.md` for verification expectations.
