# WAITLAB

[![Release](https://img.shields.io/github/v/release/Aayush-Kadam/WaitLab?label=release)](https://github.com/Aayush-Kadam/WaitLab/releases/tag/v1.0.0)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22672849.svg)](https://doi.org/10.5281/zenodo.22672849)
[![Verification](https://github.com/Aayush-Kadam/WaitLab/actions/workflows/ci.yml/badge.svg)](https://github.com/Aayush-Kadam/WaitLab/actions/workflows/ci.yml)
[![Python 3.10–3.12](https://img.shields.io/badge/python-3.10--3.12-3776AB)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**A computational laboratory for strategic delay and endogenous composition in dynamic matching**

When agents remain unmatched, they change both market thickness and the composition of the future pool. WAITLAB asks when that feedback amplifies waiting, destabilizes equilibrium, and changes the effect of policy—and turns the paper's theory into a transparent research workflow:

**Theory → Operator → Simulation → Identification → Policy**

> **Scientific scope:** all datasets, estimates, charts, bootstrap intervals, and counterfactuals in WAITLAB are synthetic/computational. They are not empirical evidence or empirical validation.

## Research materials

| Start here | Public resource |
|---|---|
| Interactive exhibit | **[Launch WAITLAB](https://ghfupthals7m3sza4lukku.streamlit.app/)** |
| Source paper | [*Waiting for a Better Pool* (PDF)](docs/Waiting_for_a_Better_Pool.pdf) |
| Computational companion | [Nine-page companion (PDF)](docs/WAITLAB_Computational_Companion.pdf) |
| Versioned release | [WAITLAB v1.0.0 — Initial Research Release](https://github.com/Aayush-Kadam/WaitLab/releases/tag/v1.0.0) |
| Citable software archive | [Zenodo record and DOI 10.5281/zenodo.22672849](https://doi.org/10.5281/zenodo.22672849) |
| Reproducibility evidence | [Verification report](REPRODUCIBILITY_REPORT.md) · [Audit report](AUDIT_REPORT.md) |

![WAITLAB guided demonstration: mechanism, fold, operator, recovery, and policy](artifacts/demo/waitlab_demo.gif)

## What WAITLAB demonstrates

- A marginal waiter can be a strategic substitute below an endogenous type cutoff and a complement above it.
- The scalar benchmark develops a positive equilibrium pair only at the paper's fold threshold, with feasibility checked separately from algebraic roots.
- The numerical response operator separates contraction, invertibility, a mode near +1, and full fold evidence.
- Randomized synthetic retention shocks recover a known local response matrix **J** with bootstrap, Monte Carlo, and low-rank diagnostics.
- Computational policies can restore a chosen stability margin without being described as welfare optimal.

## Reproduce

Python 3.10–3.12 is supported.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m waitlab.release_check
```

Launch the five-tab app locally with:

```bash
python -m streamlit run app.py
```

For deterministic artifact regeneration, run `python -m waitlab.reproduce`. Full environment, notebook, packaging, and verification details are in [REPRODUCIBILITY_REPORT.md](REPRODUCIBILITY_REPORT.md).

## Paper-to-code map

| Paper object | Implementation | Verification boundary |
|---|---|---|
| Equations (6)–(9), (16)–(17) | [`retention.py`](src/waitlab/retention.py) | Exact frozen-value formulas plus validated cutoff |
| Equations (19)–(32) | [`benchmark.py`](src/waitlab/benchmark.py) | Exact scalar benchmark, feasibility, stability, welfare, charge |
| Equations (10)–(14) | [`operator.py`](src/waitlab/operator.py), [`spectral.py`](src/waitlab/spectral.py) | Finite-dimensional resolvents and explicit response specification |
| Equation (13) channels | `jacobian_decomposition` | Symmetric computational attribution; not uniquely implied by theory |
| Theorem 1 | `map_fold_diagnostics` | Numerical necessary-condition checklist, not a proof |
| Appendix D mapping | [`identification.py`](src/waitlab/identification.py) | Synthetic randomized-shock recovery only |
| Policy illustrations | [`policy.py`](src/waitlab/policy.py) | Declared-cost computational counterfactuals |

See the [full paper-to-code map](docs/PAPER_TO_CODE.md) and [computational specification](docs/COMPUTATIONAL_SPECIFICATION.md).

## Verification status

The `v1.0.0` research engine passed 29 tests, Ruff static checks, deterministic reproduction, clean-kernel notebook execution, source/wheel builds, and five-tab Streamlit AppTest coverage. The public deployment was additionally smoke-tested across all five tabs on 9 September 2026. See [FINAL_PUBLICATION_REPORT.md](docs/FINAL_PUBLICATION_REPORT.md) for the final public record.

## Interpretation guardrails

- Equation (7) is frozen-value accounting, not the full equilibrium effect.
- Invertibility, contraction, instability, and fold evidence are different claims; a spectral radius above one alone does not establish a fold.
- Information has no unconditional welfare or stability sign.
- The scalar critical charge restores stability in its benchmark; it is not automatically welfare optimal.
- Equation (33) needs an application-specific generator and boundary conditions and is not fabricated here.

## Citation and license

Cite WAITLAB v1.0.0 using [DOI 10.5281/zenodo.22672849](https://doi.org/10.5281/zenodo.22672849). Machine-readable citation metadata are in [`CITATION.cff`](CITATION.cff). Code is released under the [MIT License](LICENSE); see [CONTRIBUTING.md](CONTRIBUTING.md) for verification expectations.

### Feasible benchmark diagnostics (private additive candidate)

The original `adjustment`, `equilibria`, and `critical_charge` methods and historical
artifacts retain their original benchmark semantics. The unprojected payoff-gap
law has a negative derivative of the state at zero, so it is not the bounded
state dynamics. For the feasible scalar law use `projected_adjustment(x)`, which
returns `best_response(x) - x` on the closed unit interval. For an interior fixed
point, `interior_stability(x)` distinguishes continuous local linear stability
(response slope minus one < 0) from discrete full best-response iteration
(absolute response slope < 1). Marginal tests return inconclusive, not a nonlinear
stability certification. These tests apply only to the scalar benchmark, not the
separate stationary theory in the provisional paper.

`constrained_charge()` returns the infimum nonnegative charge and the maximizing
feasible state of the zero-charge payoff gap on [0, 1]. Equality can retain a
positive fixed point at an interior fold or at the upper boundary. A strictly
larger charge removes positive feasible fixed points in this scalar model. This
is not a welfare optimal policy or empirical result. No original API, app tab,
release label or published artifact is reinterpreted by these additive methods.
