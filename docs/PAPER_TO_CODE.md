# Paper-to-code specification

The paper is authoritative. WAITLAB preserves three separate fixed points (stationary pool, Bellman value, and waiting response), and calls the general numerical model an explicit computational instantiation. It never treats synthetic evidence as empirical validation.

| Paper object | Conditions and caveat preserved | Code | Regression/diagnostic |
|---|---|---|---|
| Eq. (2), match hazard | Meeting rate, partner distribution, acceptance probability are distinct | `operator.py: match_probability`, `stationary_pool`; `simulation.py` | stationary-pool tests |
| Eqs. (3)-(4), Lemma 1 | Fixed types; positive total exit; existence is not uniqueness | `WaitingResponseModel.stationary_pool` | positivity, residual, convergence |
| Eq. (5) | Schematic Bellman equation; no universal primitive specification | configurable finite-dimensional value derivative | resolvent identity test |
| Eqs. (6)-(7), Lemma 2 | Frozen strategies and values; direct effect only | `retention.decompose` | finite-difference identity |
| Eqs. (8)-(9), Corollaries 1-2 | Unique cutoff only with monotonicity and range inclusion | `retention.cutoff` returns `None` otherwise | cutoff/range tests |
| Eqs. (10)-(11), Proposition 1 | Inverse if 1 outside spectrum; Neumann series only if spectral radius below 1 | `bellman_resolvent`, `neumann_resolvent` | exact-vs-series test |
| Eq. (12) | H composed with pool map and waiting advantage | `WaitingResponseModel.response/solve` | fixed-point residual |
| Eq. (13) | Conceptual T/C/G split; numerical allocation is specification-dependent | `jacobian_decomposition` uses symmetric Shapley attribution | exact reconstruction plus explicit caveat |
| Eq. (14), Proposition 2 | Invertibility gives local isolation; contraction separately gives iterative stability | `spectral.py` | noncontraction-but-invertible test |
| Eq. (15), Theorem 1 | Simple real +1, Fredholm index zero, transversality, nonzero curvature; boundary equilibrium separate | `fold_diagnostics` | no false fold from radius alone |
| Eqs. (16)-(17), Proposition 3 | Holds N,F fixed; aggregate sign remains ambiguous | `information_polarization` | centered derivative test |
| Eq. (18), Proposition 4 | Simple real eigenvalue; structural partial differs from equilibrium-path total | `eigenvalue_loading` | numerical spectral diagnostics |
| Eqs. (19)-(24), Propositions 5-6 | Interior feasibility and x=1 inequality separate; stability tied to stated ODE | `benchmark.py` | threshold, roots, derivative signs |
| Eqs. (25)-(26), Proposition 7 | Additional benchmark welfare accounting; stability does not imply welfare loss | `welfare_change/dominated` | sign threshold test |
| Eqs. (27)-(29) | Local two-type externality approximation, not global optimal taxes | documented policy interfaces | reported as local only |
| Eqs. (30)-(32), Proposition 8 | Stability-restoring, not welfare-optimal; strict elimination above critical charge | `critical_charge`, policy lab | charge theorem test |
| Eq. (33), Appendix B.1 | Evolving types require a specified generator and boundary conditions | interface documented; not silently implemented | explicit limitation |
| Appendix B.2-B.3 | Finite dimensions make Fredholm automatic; simplicity still verified; existence != uniqueness | `spectral.py`, solver metadata | rank/condition checks |
| Appendix C | Root feasibility; bounded nonlinear responses near fold; stability != optimality | benchmark/simulation/policy | boundary and basin outputs |
| Appendix D, Table D.1 | No invented data; pre-treatment prediction; exogenous shocks; joint uncertainty | `identification.py` | recovery, bootstrap, Monte Carlo |

The operator's matching, signal, response, and congestion functions are explicit defaults behind `ComputationalSpecification`; users may replace them in applications. They are not asserted to be uniquely implied by the paper.
