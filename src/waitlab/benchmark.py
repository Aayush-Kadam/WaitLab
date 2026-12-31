"""Exact closed-form benchmark from paper equations (19)-(32)."""

from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class BenchmarkParameters:
    alpha: float = 0.08
    rho: float = 0.12
    eta: float = 1.20
    L: float = 0.25
    pi: float = 1.0
    cbar: float = 0.55
    tau: float = 0.0

    def validate(self):
        primitives = [self.alpha, self.rho, self.eta, self.L, self.pi, self.cbar, self.tau]
        if not np.all(np.isfinite(primitives)) or min(primitives[:-1]) <= 0 or self.tau < 0:
            raise ValueError("Paper benchmark requires finite positive primitives and finite tau >= 0")


class BenchmarkModel:
    def __init__(self, params: BenchmarkParameters):
        params.validate(); self.p = params

    @property
    def A(self): return self.p.alpha + self.p.rho * self.p.L + self.p.tau
    @property
    def C(self): return self.p.cbar + self.p.rho * self.p.pi
    def mass(self, x): return self.p.pi * np.asarray(x) + self.p.L
    def high_share(self, x): return self.p.pi * np.asarray(x) / self.mass(x)
    def waiting_advantage(self, x):
        return -self.p.alpha - self.p.tau - self.p.rho * self.mass(x) + self.p.eta * self.high_share(x)
    def best_response(self, x): return np.clip(self.waiting_advantage(x) / self.p.cbar, 0.0, 1.0)
    def adjustment(self, x): return self.waiting_advantage(x) - self.p.cbar * np.asarray(x)
    def projected_adjustment(self, x):
        """Feasible continuous-time best-response adjustment on [0, 1].

        Distinct from historical unprojected payoff-gap adjustment().
        """
        state = np.asarray(x, dtype=float)
        if not np.all(np.isfinite(state)) or np.any((state < 0) | (state > 1)):
            raise ValueError("State must be finite and in [0, 1]")
        return self.best_response(state) - state

    def interior_stability(self, x, tolerance=1e-9):
        """Local linear tests for an interior best-response fixed point.

        Nonhyperbolic cases are inconclusive, not certified stable/unstable.
        """
        if not np.isfinite(x) or not 0 < x < 1:
            raise ValueError("Stability diagnostic requires an interior state")
        if not np.isfinite(tolerance) or tolerance <= 0:
            raise ValueError("Tolerance must be positive and finite")
        if abs(float(self.projected_adjustment(x))) > tolerance:
            raise ValueError("State does not satisfy the fixed point within tolerance")
        response_slope = float(self.adjustment_derivative(x) / self.p.cbar + 1)
        continuous_slope = response_slope - 1
        discrete_margin = abs(response_slope) - 1
        return {
            "response_slope": response_slope,
            "continuous_slope": continuous_slope,
            "continuous_stable": None if abs(continuous_slope) <= tolerance else continuous_slope < 0,
            "discrete_stable": None if abs(discrete_margin) <= tolerance else discrete_margin < 0,
        }

    def constrained_charge(self):
        """Infimum nonnegative charge for removing positive feasible fixed points.

        Equality need not eliminate a positive fixed point (fold or x=1).
        Unconstrained historical critical_charge() is deliberately unchanged.
        """
        x = float(np.clip((np.sqrt(self.p.eta * self.p.pi * self.p.L / self.C) - self.p.L)
                          / self.p.pi, 0.0, 1.0))
        # Compute the zero-charge payoff gap directly; subtracting and adding a
        # large current tau can erase the entire economically relevant gap.
        maximum = float(-self.p.alpha - self.p.rho * self.mass(x)
                        + self.p.eta * self.high_share(x) - self.p.cbar * x)
        return max(maximum, 0.0), x

    def threshold(self): return (np.sqrt(self.A) + np.sqrt(self.C * self.p.L / self.p.pi)) ** 2
    def fold_state(self): return np.sqrt(self.A * self.p.L / (self.C * self.p.pi))
    def discriminant(self):
        K = self.p.eta * self.p.pi - self.C * self.p.L - self.A * self.p.pi
        return K * K - 4 * self.C * self.p.pi * self.A * self.p.L
    def algebraic_roots(self):
        K, D = self.p.eta * self.p.pi - self.C*self.p.L-self.A*self.p.pi, self.discriminant()
        if D < -1e-12 or K <= 0: return []
        s = np.sqrt(max(D, 0.0)); den = 2*self.C*self.p.pi
        return [float((K-s)/den), float((K+s)/den)]
    def equilibria(self):
        roots = [{"x": 0.0, "kind": "boundary", "stable": True}]
        for x in self.algebraic_roots():
            if 0 < x < 1:
                roots.append({"x": x, "kind": "interior", "stable": bool(self.adjustment_derivative(x) < 0)})
        if self.waiting_advantage(1.0) >= self.p.cbar:
            roots.append({"x": 1.0, "kind": "boundary", "stable": None})
        return roots
    def adjustment_derivative(self, x):
        return -self.p.rho*self.p.pi + self.p.eta*self.p.pi*self.p.L/self.mass(x)**2 - self.p.cbar
    def dx_deta(self, x, branch):
        D = self.discriminant()
        if D <= 0: return np.inf if branch == "+" else -np.inf
        return self.p.pi*x/(np.sqrt(D) if branch == "+" else -np.sqrt(D))
    def welfare_change(self, x): return 2*self.p.pi*x*(self.p.cbar*x/2-self.p.rho*self.p.L)
    def welfare_dominated(self, x): return x < 2*self.p.rho*self.p.L/self.p.cbar
    def critical_charge(self):
        inner = max(np.sqrt(self.p.eta)-np.sqrt(self.C*self.p.L/self.p.pi), 0.0)
        return max(inner**2-(self.p.alpha+self.p.rho*self.p.L), 0.0)
    def information_threshold(self, eta0, sensitivity):
        if sensitivity <= 0: raise ValueError("sensitivity must be positive")
        return (self.threshold()-eta0)/sensitivity
    def with_policy(self, **kwargs): return BenchmarkModel(replace(self.p, **kwargs))
