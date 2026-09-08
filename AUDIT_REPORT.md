# WAITLAB adversarial audit report

**Audit date:** 2026-09-08  
**Authoritative specification:** *Waiting for a Better Pool: Strategic Delay, Endogenous Composition, and Feedback Instability in Dynamic Matching* (25-page supplied PDF)  
**Audited baseline:** WAITLAB 0.1.0 in the prior task output directory  
**Baseline checks:** 13/13 tests pass; `ruff check .` fails with five import-order findings; repository is not a Git repository.

## Executive verdict

The scalar benchmark (`benchmark.py`) and frozen-value retention identity (`retention.py`) reproduce the paper's displayed formulas correctly for their intended interiors. The project also consistently labels generated evidence as synthetic/computational. However, the finite-dimensional operator layer currently presents an illustrative channel construction as if it were a derivative-level implementation of the paper's `J^T + J^C + J^G` chain-rule decomposition. Spectral and fold utilities are not robust enough for hostile use near singularity, and the synthetic identification and nonlinear-response routines omit key rank, mode-tracking, and convergence safeguards. The current 13-test suite is a useful smoke suite, not release-grade theorem/numerical verification.

No code was modified before this report was completed.

## CRITICAL

No finding demonstrates that a displayed scalar theorem is coded with the wrong formula. Release as v1.0 is nevertheless blocked by the HIGH findings below because they can support materially incorrect scientific interpretations.

## HIGH

### H1 - The reported T/C/G split is not the paper's derivative decomposition

- **Location:** `src/waitlab/operator.py`, `WaitingResponseModel.channel_advantages`, `response`, and `jacobian_decomposition`; claims in `README.md` and `docs/PAPER_TO_CODE.md`.
- **Issue:** The code builds three ad hoc *level* indices, differentiates each separately through a nonlinear logistic link, and assigns all interaction residual to G. Its C level compares the endogenous pool with a uniform distribution rather than applying Equation (7)'s marginal retained-type deviation from the current pool average. This is a useful illustrative attribution convention, but it is not a chain-rule implementation of Equation (13).
- **Why it matters:** A user can read the heatmaps as the paper's kernels even though the allocation is specification-dependent and nonlinear interactions are not identified by the paper.
- **Fix:** Rename the objects as a computational channel attribution; compute total J from the full map; use a symmetric path/Shapley attribution for nonlinear interactions; expose exact reconstruction and disclose non-uniqueness.
- **Missing tests:** Current-pool centering, permutation behavior, exact reconstruction, and finite-difference checks under the documented rule.

### H2 - Solvers accept invalid primitives and silently consume nonconverged states

- **Location:** `src/waitlab/operator.py`, `ComputationalSpecification`, `stationary_pool`, `channel_advantages`, and `solve`.
- **Issue:** There is no parameter validation for type count, positive rates, elasticity, damping, tolerance, or finite inputs. `channel_advantages` discards stationary-pool convergence metadata and downstream routines may use a non-equilibrium iterate.
- **Why it matters:** Near feedback boundaries, nonconvergence is substantive evidence. Jacobians, spectra, policies, and experiments can otherwise be evaluated at invalid states.
- **Fix:** Add strict validation, returned-iterate residuals, typed convergence failures or a strict switch, and propagation of nested solver metadata.
- **Missing tests:** Invalid primitives, NaN/Inf, forced nonconvergence, near-zero mass, residual accuracy, and downstream refusal of unconverged states.

### H3 - Left-eigenvector normalization and critical-mode selection are unsafe

- **Location:** `src/waitlab/spectral.py`, `spectrum` and `eigenvalue_loading`.
- **Issue:** Left eigenvectors from `J.T` are normalized with Hermitian `np.vdot`, mixing bilinear and conjugate conventions for complex modes. Matching uses only nearest eigenvalue and reports the mode nearest +1 as `critical` even if complex or poorly isolated.
- **Why it matters:** Equation (18) and fold projections can be wrong or meaningless precisely when the paper requires care.
- **Fix:** Use a documented consistent pairing; report separation and eigenvector conditioning; preserve complex loadings; distinguish `nearest_to_one` from a verified simple real candidate.
- **Missing tests:** Nonsymmetric matrices with complex pairs, nearly repeated and defective matrices, phase invariance, and finite-difference eigenvalue sensitivity.

### H4 - `fold_supported` can be asserted without computing the theorem's conditions

- **Location:** `src/waitlab/spectral.py`, `fold_diagnostics`.
- **Issue:** Transversality and curvature are caller-supplied scalars with no enforced link to `Phi`, the parameter direction, eigenvectors, or `D^2 Phi[r,r]`. A near-one but nonsingular J can be labeled supported. Algebraic simplicity is approximated only by an absolute eigenvalue count; boundary checks are absent.
- **Why it matters:** Theorem 1 explicitly rejects a spectral-radius shortcut.
- **Fix:** Add a map-based diagnostic computing `Phi_kappa` and directional curvature, with residuals and scale-aware tolerances; report singularity, simplicity, transversality, curvature, and boundary status separately.
- **Missing tests:** Scalar fold normal form; transcritical/pitchfork; -1 and complex crossings; repeated +1; near-but-not-at +1; zero transversality/curvature; boundary roots.

### H5 - Bootstrap eigenvalue inference does not track a stable mode

- **Location:** `src/waitlab/identification.py`, `bootstrap_response`.
- **Issue:** Each draw selects whichever eigenvalue is closest to 1 and discards its imaginary part. Mode switching, complex modes, and repeated/ill-conditioned modes are hidden.
- **Why it matters:** The CI may combine different eigenmodes and falsely appear to describe a simple real stability eigenvalue.
- **Fix:** Match draws to a prespecified baseline eigenpair using eigenvalue and eigenvector overlap; retain complex/ambiguity diagnostics.
- **Missing tests:** Mode crossing, complex pairs, repeated modes, phase flips, and coverage for a separated real mode.

### H6 - Identification standard errors lack rank and covariance safeguards

- **Location:** `src/waitlab/identification.py`, `estimate_response`.
- **Issue:** It explicitly inverts `X'X`, does not check `n > k+1`, rank, conditioning, dimensions, or finite data, and does not label its iid homoskedastic covariance assumption.
- **Why it matters:** The public API overgeneralizes beyond the synthetic Gaussian design.
- **Fix:** Validate rank/sample size, use stable covariance calculations, label assumptions, optionally add HC covariance, and return design diagnostics.
- **Missing tests:** Collinearity, undersampling, zero shock variance, heteroskedasticity, shape mismatch, and nonfinite data.

### H7 - Nonlinear shock experiments can report unconverged results as valid

- **Location:** `src/waitlab/simulation.py`, `shock_response_experiment`.
- **Issue:** Base convergence is ignored, perturbed convergence is not reported, direction is not validated, `(I-J)^{-1}` has no conditioning guard, and clipping can invalidate an interior linearization.
- **Why it matters:** Near a fold, nonconvergence and boundary contact are central outcomes, not implementation noise.
- **Fix:** Return convergence/iterations/residual/boundary contact/condition number and refuse or explicitly regularize singular systems.
- **Missing tests:** Singular and near-singular systems, direction mismatch, nonconvergence, boundary contact, and first-order error scaling.

## MEDIUM

### M1 - Benchmark boundary and tangency metadata are incomplete

- **Location:** `src/waitlab/benchmark.py`, `algebraic_roots` and `equilibria`.
- **Issue:** The fold root is returned twice without multiplicity; x=1 has no one-sided stability classification; infeasible algebraic roots are silently dropped.
- **Fix/tests:** Return structured root metadata and test the exact fold, x*=1, upper-root collision, and equality at x=1.

### M2 - Retention/cutoff routines do not enforce regularity conditions

- **Location:** `src/waitlab/retention.py`.
- **Issue:** Bounds, positive meeting rate, dimensions, nonnegative masses, monotonicity, finite inputs, and positive mass are not consistently validated; endpoint equality is exact.
- **Fix/tests:** Validate inputs, use tolerances, expose complement/substitute sets for nonmonotone cases, and test flat/nonmonotone psi, zero mass/rate, negative weights, and endpoints.

### M3 - Policy search assumes monotonic stabilization and underspecifies cost

- **Location:** `src/waitlab/policy.py`.
- **Issue:** It accepts invalid intensities/costs/grids, stops at the first stabilizing grid point, accepts unconverged states, and defines cheapest only by intensity times a declared weight.
- **Fix/tests:** Evaluate all candidates, validate inputs, propagate solver status, state the cost functional, and test nonmonotone paths, unsorted grids, negative costs, stable baselines, and infeasibility.

### M4 - The stochastic simulator lacks validation and empty-state safeguards

- **Location:** `src/waitlab/simulation.py`.
- **Issue:** Invalid probabilities/counts are accepted; empty pools yield NaN mean types without an explicit flag; shock timing/estimand is underdocumented.
- **Fix/tests:** Validate schemas, define empty-pool summaries, and test no-agent, 0/1 probabilities, shock timing, and seeded reproducibility.

### M5 - Reproduction omits notebook, lint, artifact, and app verification

- **Location:** `src/waitlab/reproduce.py`, `scripts/reproduce.ps1`, and the notebook.
- **Issue:** The advertised path does not execute the notebook, lint, validate outputs, or smoke-test Streamlit. Notebook cells lack IDs and have lint findings.
- **Fix/tests:** Add a minimal full-release command, clean-kernel notebook execution, artifact assertions, and a headless app health check.

### M6 - Packaging permits dependency drift and includes generated junk

- **Location:** repository root and `pyproject.toml`.
- **Issue:** No `.gitignore`; caches and `src/waitlab.egg-info` exist; dependencies have no upper bounds/lock; compatibility is not matrix-tested; config behavior assumes an editable checkout.
- **Fix/tests:** Add ignore rules, omit generated junk, add constraints/lock metadata, test built wheels, and add a supported-Python matrix.

### M7 - CI omits release-critical checks

- **Location:** `.github/workflows/ci.yml`.
- **Issue:** CI runs editable install, tests, and reproduction only on Python 3.11. It misses the five current Ruff failures, notebook execution, wheel install, and Streamlit startup.
- **Fix/tests:** Add lint, build/wheel install, notebook execution, artifact assertions, app smoke, and multiple Python versions.

## LOW

### L1 - Public APIs lack reusable contracts

- **Location:** all modules and `README.md`.
- **Issue:** Many functions omit docstrings, units, shapes, domains, and return semantics; compressed one-line formatting hinders review.
- **Fix:** Add typed APIs, concise scientific docstrings, and explicit labels on result tables.

### L2 - App and figures need accessibility and academic presentation polish

- **Location:** `src/waitlab/figures.py` and `app.py`.
- **Issue:** Parameter definitions, status hierarchy, warnings, guided demo, figure closure, and AppTest coverage are absent.
- **Fix/tests:** Add restrained styling, metrics/help/caveats, close figures, and five-tab smoke tests.

### L3 - Version metadata is duplicated

- **Location:** `src/waitlab/__init__.py`, `pyproject.toml`, and `CITATION.cff`.
- **Issue:** Version 0.1.0 is manually repeated; repository/live-app identifiers are appropriately absent before deployment.
- **Fix/tests:** Use package metadata as source of truth and validate citation metadata. Do not set 1.0 until all gates pass.

## Confirmed-correct or appropriately limited areas

- Equation (7)'s frozen-value decomposition is correct for positive mass.
- Equation (8)'s cutoff target and Equation (17)'s fixed-N,F polarization derivative are algebraically correct.
- Equations (19)-(23), Proposition 6 branch signs, Equation (24), welfare Equations (25)-(26), and charge Equations (30)-(31) are correct in `benchmark.py`.
- Resolvents use `(I-A)^-1` and `(I-J)^-1` correctly when nonsingular, subject to missing conditioning safeguards.
- Outputs are consistently labeled synthetic/computational and do not claim empirical validation.
- Equation (33) is correctly left as an application-specific generator/boundary extension.

## Release gates

1. Resolve H1-H7 and add regression tests.
2. Resolve M1-M7 or document retained limitations in the public specification.
3. Pass clean source and wheel installs, tests, lint, notebook execution, reproduction, five-tab app smoke, and artifact validation.
4. Only then synchronize to 1.0.0, write the final report, and tag v1.0.0.

