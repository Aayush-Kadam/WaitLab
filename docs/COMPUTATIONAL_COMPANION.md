# WAITLAB: Numerical Implementation and Synthetic Identification of Strategic Delay in Dynamic Matching

**A computational companion to _Waiting for a Better Pool_**  
Aayush Kadam  
Version 1.0 research release - September 2026

## Abstract

WAITLAB is a reproducible numerical companion to a theoretical model of strategic delay in a dynamic two-sided matching market. The central mechanism is that an agent who remains unmatched changes both the mass and the composition of the future pool. The software implements the paper's frozen-value retention identity and scalar benchmark directly, then supplies an explicit finite-dimensional computational specification for stationary pools, behavioral response, spectral diagnostics, stochastic illustration, synthetic identification, and policy comparison. This note documents the discretization, algorithms, diagnostics, uncertainty calculations, and reproducibility checks. Every dataset, estimate, bootstrap interval, Monte Carlo result, and counterfactual produced by WAITLAB is synthetic or computational. These exercises demonstrate implementation and identification logic; they are not empirical validation.

## 1. Research object and computational boundary

The paper distinguishes three fixed points: the stationary unmatched pool, the Bellman value system, and the waiting-response map. WAITLAB preserves this distinction. The closed-form benchmark and marginal-retention expressions are direct implementations of displayed equations. The multidimensional operator layer is one replaceable numerical example because the general theory intentionally leaves matching, signals, generators, and behavioral primitives open.

The computational pipeline is:

1. evaluate the frozen-value marginal effect of retaining a type-z participant;
2. solve a finite-dimensional stationary-pool map;
3. map the induced pool into waiting probabilities and solve the behavioral fixed point;
4. differentiate the full response numerically to obtain J;
5. assess contraction, invertibility, a mode near +1, and fold conditions separately;
6. simulate controlled synthetic shocks and recover J by randomized-design regression;
7. compare policy perturbations under a declared stability margin and declared cost weights.

The word "operator" refers to the discretized derivative of the waiting-response map. It is not inferred from real observations in the included examples.

## 2. Exact marginal-retention accounting

For opposite-side unmatched measure mu with positive mass N and normalized distribution F, the evaluator's instantaneous meeting option is a(N) times the pool-average option value. Adding an infinitesimal type-z mass gives three direct terms: a thickness effect a'(N) times the average option; a centered composition effect a(N)/N times the difference between the retained type's option value and the current pool average; and minus the congestion derivative.

`retention.decompose` evaluates these terms element by element. It requires nonnegative weights with positive total mass, finite option values, and a positive finite meeting rate. The composition term is centered by construction: its mass-weighted integral is zero. This is a frozen-value derivative. It does not include induced value, strategy, or future-pool responses.

When the partner-value function is continuous and strictly increasing and the target lies in its range, `retention.cutoff` solves the paper's scalar cutoff equation by a bracketed root finder. Endpoint tolerance is explicit. If range inclusion fails, the routine returns no scalar cutoff; if monotonicity is unavailable, the companion function reports disjoint complement, neutral, and substitute sets on a grid, assigning effects numerically close to zero only to the neutral set. This avoids inventing uniqueness where the theorem's conditions do not hold.

## 3. Closed-form benchmark

The benchmark has a fixed low-type mass L, potential high-type mass pi, and high-type waiting share x in [0,1]. Total mass is pi x + L and the high-type share is pi x divided by total mass. The gross high-type waiting advantage subtracts baseline delay and congestion and adds a composition benefit proportional to the high share. Uniform private waiting costs produce a clipped linear best response.

At an interior equilibrium, the fixed-point condition reduces to the quadratic in Equation (21). WAITLAB evaluates the discriminant, the positive algebraic roots, the fold threshold eta*, and the double-root state x*. Economic feasibility is imposed separately: algebraic roots outside (0,1) are not reported as interior equilibria, and x=1 is checked by its own best-response inequality. Stability labels refer only to the continuous adjustment law stated in the paper. The lower positive branch has a positive adjustment derivative and is unstable; the upper branch has a negative derivative and is stable.

Welfare change is evaluated under the additional accounting in Equations (25)-(26), not as a general planner solution. The critical waiting charge implements Equations (30)-(31). Equality leaves the tangency, so strict removal of the positive pair requires a charge above the critical value in the multiplicity region. Tests cover the threshold, roots, branch signs, welfare sign change, and strict charge condition.

## 4. Finite-dimensional stationary pool

The continuous type space is represented by evenly spaced interior bins. Arrivals are distributed uniformly across bins. Given a waiting vector w, the stationary-pool routine iterates a discretized flow-balance map. Each bin's stock equals its arrival flow divided by exogenous departure plus an endogenous match-exit hazard. The hazard depends on total pool mass, the partner distribution, a bounded match-probability matrix, and one minus the retained waiting probability.

Iteration uses damping. A small damped step alone does not establish convergence. The solver must verify that the undamped fixed-point residual at the returned iterate is no larger than the requested tolerance. Parameters, shapes, finite values, tolerance, iteration limit, and damping are validated. Downstream scientific routines request strict convergence and fail explicitly rather than silently using a last iterate.

This solver establishes a numerical fixed point for the declared discretization. It does not prove global uniqueness of the paper's stationary measure. Type evolution under Equation (33) is not implemented because it requires an application-specific generator, domain, and boundary conditions.

## 5. Waiting-response fixed point and Jacobian

The computational waiting response uses a smooth logistic cost-distribution link. Its index contains chosen thickness, composition, and residual-state levels. The composition level compares the endogenous partner pool with a uniform reference distribution. This choice makes state dependence visible, but it is not the marginal retained-type expression in Equation (7).

The behavioral fixed point solves w=T(w) by damped iteration. As with the pool solver, WAITLAB reports a residual at the returned state and supports strict failure. The full Jacobian J is a centered finite-difference derivative of the complete response map. Column j measures how a small perturbation to type-j waiting changes every type-i response in the chosen computational environment.

Equation (13) is a conceptual chain-rule decomposition. With a nonlinear response link, separately toggling channel levels produces interactions, so there is no unique additive allocation without an additional convention. WAITLAB now uses a symmetric Shapley attribution across all channel coalitions. The base Jacobian plus the three attributed matrices reconstructs the full J up to numerical error. These matrices are labeled computational attribution rather than theorem-identified kernels.

## 6. Resolvents and conditioning

The Bellman and behavioral comparative-static formulas solve linear systems involving I-A and I-J. A Neumann expansion is available only when the relevant spectral radius is below one. WAITLAB keeps invertibility and contraction distinct: a matrix can have spectral radius above one while I-J remains invertible. Linear solves check dimensions and condition numbers and fail when a result would be dominated by numerical error.

Near a +1 mode, the norm of the inverse can become large. This is a local multiplier, not a prediction of unbounded realized responses. Bounded choice probabilities, nonlinear curvature, and basin changes become first order near the boundary. The nonlinear shock experiment therefore reports convergence, residual, boundary contact, and condition number alongside linear and nonlinear norms.

## 7. Spectral and fold diagnostics

WAITLAB computes right eigenvectors of J and left eigenvectors from the transpose problem, pairs the corresponding modes, and normalizes the bilinear left-right pairing to one. It reports the eigenvalue nearest +1, spectral radius, eigenvalue separation, eigenvector residual, and system condition number. A mode nearest +1 is deliberately not called proof of a fold.

The fold checklist separates five facts: proximity to a real +1 eigenvalue; algebraic simplicity at numerical tolerance; singularity of I-J; nonzero parameter transversality; and nonzero directional curvature. The map-based diagnostic estimates the parameter derivative of Phi(w,k)=w-T(w,k) and the second directional derivative along the right mode, then projects both with the normalized left mode.

Finite dimensions make the Fredholm index condition automatic, but do not make simplicity, transversality, or curvature automatic. Boundary equilibria remain separate. Regression tests reject a -1 crossing, repeated +1 modes, and shortcut claims, and accept the scalar saddle-node normal form. Numerical diagnostics support evidence at a candidate; they are not a formal proof for the general infinite-dimensional model.

## 8. Stochastic simulation

The simulator creates two synthetic sides with fixed continuous types and private waiting costs. In each discrete period it draws Poisson arrivals, samples cross-side meetings without replacement, generates a noisy compatibility signal, applies mutual acceptance through a threshold rule, and draws exogenous departures. A retention shock can prevent a fraction of otherwise accepted matches for targeted partner types at a specified period.

The simulator validates counts, probabilities, information, and shock intensity. It records pool sizes, average types, matches, exits, empty-pool indicators, and an explicit synthetic label. It is a mechanism illustration: its discrete timing is not claimed as an exact simulation of the paper's continuous-time process, and it is not a structural estimator.

The basin experiment applies the paper's scalar adjustment law with a bounded Euler step. It illustrates the zero branch, the unstable separator, and the high-delay basin where those objects are feasible. It does not claim a universal learning dynamic.

## 9. Linear versus nonlinear shock experiments

At a converged computational equilibrium, a small exogenous response-direction perturbation has local prediction (I-J)^-1 times the direction. WAITLAB compares this first-order response with a new bounded fixed point for several shock magnitudes. Away from singularity, approximation error should shrink faster than the shock norm. Near singularity or boundary contact, that local comparison can fail even when the nonlinear state remains bounded.

Every row reports the shock magnitude, linear and nonlinear norms, approximation error, iteration count, residual, convergence status, boundary contact, and condition number. These fields prevent a failed iteration from masquerading as nonlinear stabilization.

## 10. Synthetic identification of J

The identification laboratory generates randomized mean-zero retention shocks Z and responses Y=Z J' plus Gaussian noise. Multivariate OLS estimates each response equation with an intercept. The estimator validates sample size, dimensions, rank, finite values, and design conditioning. Reported standard errors use the stated iid homoskedastic covariance formula; they should be replaced by a design-appropriate covariance estimator in an application.

The bootstrap resamples rows, re-estimates J, and tracks a baseline eigenmode using both eigenvalue proximity and eigenvector overlap. It retains complex values and reports the fraction of draws producing a real matched mode. This avoids pooling whichever eigenvalue happens to be closest to one in each draw. Ambiguous or poorly separated modes remain a limitation requiring stronger inference.

Monte Carlo experiments repeat the randomized design over sample sizes and report elementwise bias, RMSE, and sign recovery only for genuinely nonzero entries. Because the truth is known, these are software and design diagnostics. They do not demonstrate that real platform shocks are exogenous or that type measurements are valid.

## 11. Low-rank recovery

Large response matrices may be approximated by a truncated singular-value decomposition. `low_rank` validates the requested rank and returns the best Frobenius-norm approximation for that rank. The app compares its error with full-matrix error in the synthetic experiment.

Low rank is a compression assumption, not a theorem of the model. A strong leading singular structure need not correspond to a simple real eigenvalue near +1, especially for nonsymmetric or nonnormal matrices. Applied use should select rank with held-out prediction or a prespecified criterion and propagate rank uncertainty into stability diagnostics.

## 12. Numerical convergence and verification

The release suite includes algebraic theorem regressions, finite-difference checks of Equation (7), cutoff centering, discretization comparisons, strict nonconvergence tests, invalid-domain tests, nonsymmetric spectral sensitivity, fold counterexamples, synthetic recovery, bootstrap mode tracking, simulation edges, policy-grid validation, and two Streamlit AppTest workflows covering all five tabs.

The clean-room procedure creates a new virtual environment, installs the project and development dependencies, runs 29 tests and Ruff, regenerates artifacts, executes the notebook in a clean kernel, builds both source and wheel distributions, and imports the built package. The successful Windows reference used Python 3.12.10, NumPy 2.5.3, SciPy 1.18.1, pandas 3.0.5, Matplotlib 3.11.1, and Streamlit 1.63.0. Hosted CI is configured for Python 3.10-3.12 on Ubuntu and will become independently observable after publication.

## 13. Policy counterfactuals

The policy lab perturbs one declared computational primitive at a time: a waiting-charge index, visibility duration through departure, priority through meeting scale, disclosure coarsening through the information index, an immediate-match subsidy index, or a targeted reduction in response slope. For each candidate it resolves the equilibrium and pool, verifies convergence, and computes spectral radius.

The stabilizing search evaluates every point on the supplied grid and minimizes intensity times a user-declared policy weight among points satisfying a chosen spectral-radius margin. It does not assume monotonicity. "Cheapest" refers only to this declared grid cost; it is not a social-welfare calculation. Policies can alter selection, surplus, incidence, revenue, and transition dynamics outside this criterion.

## 14. Limitations and extension points

The principal limitation is deliberate: the multidimensional matching technology is an illustrative specification. The channel attribution, uniform reference distribution, logistic response, signal matrix, and policy mappings must be replaced for an empirical or institutional application. Numerical derivatives inherit discretization and step-size error. Fixed-point iteration may miss coexisting equilibria, so continuation or global root methods are appropriate when mapping branches.

The bootstrap does not solve weak identification of a repeated or highly nonnormal mode. The simulator is discrete-time and simplified. Welfare is exact only for the paper's scalar additional accounting. No output establishes external validity, identifies a real market, estimates a causal effect from observed data, or verifies the paper empirically.

## 15. Reproducibility

Install the project in a fresh Python 3.10-3.12 environment with `python -m pip install -e ".[dev]"`, then run `python -m waitlab.release_check`. This command executes the tests, static checks, deterministic reproduction, notebook, and artifact checks. Run `python -m streamlit run app.py` for the interactive exhibit. Configuration lives in `configs/default.yaml`; generated outputs live in `artifacts/`; the paper-to-code map and adversarial audit document all interpretive boundaries.

## Conclusion

WAITLAB makes the paper's central feedback mechanism inspectable without collapsing theoretical claims into a single dashboard statistic. Exact formulas remain separate from chosen numerical primitives; total response remains separate from channel attribution; contraction remains separate from invertibility; and a mode near +1 remains separate from fold evidence. The synthetic identification laboratory demonstrates what would be measured under a controlled design, while the policy laboratory makes its stability criterion and cost convention explicit. The result is a reproducible computational companion, not empirical validation.
