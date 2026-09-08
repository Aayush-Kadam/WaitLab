# Computational specification and limitations

The paper's abstract operators deliberately accommodate many matching technologies. WAITLAB therefore separates exact objects from chosen primitives.

`benchmark.py` and `retention.py` implement the paper's displayed equations directly. `operator.py` chooses bounded continuous finite-dimensional forms for arrivals, departures, acceptance, meeting values, congestion, and the waiting-cost CDF. The functions are exposed through `ComputationalSpecification` and model methods so an applied researcher can replace them.

The T/C/G display is a **computational attribution**, not a uniquely identified implementation of Equation (13). WAITLAB evaluates every coalition of the three chosen channel-level indices and uses a symmetric Shapley allocation of nonlinear interactions. The base Jacobian plus the three allocated contributions reconstructs the full numerical Jacobian. The composition level compares the current endogenous pool with a uniform reference distribution; it should not be confused with Equation (7)'s marginal retained-type derivative. Applications should replace this illustrative attribution with primitives and a chain-rule decomposition suited to their setting.

Fixed-point routines validate primitives, report residuals at the returned iterate, and can require convergence. Downstream response, policy, and shock calculations use strict convergence. Spectral routines distinguish a mode nearest +1 from a verified real simple +1 candidate and report separation, residual, and conditioning diagnostics.

The stochastic simulator is a mechanism illustration. It approximates Poisson arrivals in discrete time, draws fixed continuous types and waiting costs, applies random departures, forms meetings, generates noisy signals, and makes mutual match decisions. It is not a structural estimator or a proof of the general model.

Policy comparisons are conditional on the chosen computational specification and cost weights. They do not establish global welfare optimality.
