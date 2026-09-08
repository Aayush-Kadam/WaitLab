"""Finite-dimensional computational specification of the waiting-response map.

The primitives below are one replaceable numerical illustration. Channel
attributions are symmetric finite-difference allocations, not uniquely implied
by the paper's abstract Equation (13).
"""

from dataclasses import dataclass
from itertools import combinations
from math import factorial

import numpy as np
from scipy.special import expit


class ConvergenceError(RuntimeError):
    """Raised when a numerical fixed point is required but not obtained."""


@dataclass(frozen=True)
class ComputationalSpecification:
    n_types: int = 12
    arrival_rate: float = 1.0
    departure: float = 0.35
    meeting_scale: float = 0.55
    meeting_elasticity: float = 0.5
    congestion: float = 0.04
    information: float = 0.7
    response_slope: float = 0.8
    baseline: float = -1.0
    continuation_discount: float = 0.35

    def validate(self):
        values = np.array([
            self.arrival_rate, self.departure, self.meeting_scale,
            self.meeting_elasticity, self.congestion, self.information,
            self.response_slope, self.baseline, self.continuation_discount,
        ])
        if not np.all(np.isfinite(values)):
            raise ValueError("all specification values must be finite")
        if not isinstance(self.n_types, int) or self.n_types < 2:
            raise ValueError("n_types must be an integer of at least two")
        if self.arrival_rate <= 0 or self.departure <= 0 or self.meeting_scale <= 0:
            raise ValueError("arrival, departure, and meeting scale must be positive")
        if not 0 <= self.meeting_elasticity <= 1:
            raise ValueError("meeting_elasticity must lie in [0, 1]")
        if self.congestion < 0 or self.information < 0 or self.response_slope <= 0:
            raise ValueError("congestion/information must be nonnegative and slope positive")
        if not 0 <= self.continuation_discount < 1:
            raise ValueError("continuation_discount must lie in [0, 1)")


class WaitingResponseModel:
    def __init__(self, spec=None):
        self.s = ComputationalSpecification() if spec is None else spec
        self.s.validate()
        self.types = np.linspace(0.05, 0.95, self.s.n_types)
        self.arrivals = np.full(self.s.n_types, self.s.arrival_rate / self.s.n_types)

    def meeting_rate(self, mass):
        if not np.isfinite(mass) or mass <= 0:
            raise ValueError("pool mass must be positive and finite")
        return self.s.meeting_scale * mass**self.s.meeting_elasticity

    def option_matrix(self):
        evaluator, partner = np.meshgrid(self.types, self.types, indexing="ij")
        return (0.35 + evaluator * partner) + self.s.information * (partner - 0.5) * (
            0.4 + evaluator
        )

    def match_probability(self):
        evaluator, partner = np.meshgrid(self.types, self.types, indexing="ij")
        return expit(
            2.5 * (evaluator + partner - 1)
            + self.s.information * (evaluator * partner - 0.25)
        )

    @staticmethod
    def _solver_inputs(tol, max_iter, damping):
        if not np.isfinite(tol) or tol <= 0 or not isinstance(max_iter, int) or max_iter < 1:
            raise ValueError("tol must be positive and max_iter a positive integer")
        if not np.isfinite(damping) or not 0 < damping <= 1:
            raise ValueError("damping must lie in (0, 1]")

    def stationary_pool(self, w, tol=1e-11, max_iter=5000, damping=0.5, require_convergence=False):
        self._solver_inputs(tol, max_iter, damping)
        waiting = np.asarray(w, dtype=float)
        if waiting.shape != (self.s.n_types,) or not np.all(np.isfinite(waiting)):
            raise ValueError("w must be a finite vector with n_types entries")
        waiting = np.clip(waiting, 0.0, 1.0)
        pool = self.arrivals / self.s.departure
        converged = False
        for iteration in range(1, max_iter + 1):
            distribution = pool / pool.sum()
            hazard = self.meeting_rate(pool.sum()) * (self.match_probability() @ distribution) * (
                1.0 - waiting
            )
            update = self.arrivals / (self.s.departure + hazard)
            next_pool = damping * update + (1.0 - damping) * pool
            if np.max(np.abs(next_pool - pool)) < tol:
                pool = next_pool
                converged = True
                break
            pool = next_pool
        distribution = pool / pool.sum()
        hazard = self.meeting_rate(pool.sum()) * (self.match_probability() @ distribution) * (
            1.0 - waiting
        )
        fixed_update = self.arrivals / (self.s.departure + hazard)
        residual = float(np.max(np.abs(fixed_update - pool)))
        metadata = {"converged": converged, "iterations": iteration, "residual": residual}
        if require_convergence and not converged:
            raise ConvergenceError(f"stationary pool did not converge; residual={residual:.3e}")
        return pool, metadata

    def channel_advantages(self, w, require_convergence=True):
        """Return chosen T/C/G level indices and pool-solver metadata."""
        pool, metadata = self.stationary_pool(w, require_convergence=require_convergence)
        mass = pool.sum()
        distribution = pool / mass
        option = self.option_matrix()
        average = option @ distribution
        thickness = (
            self.s.meeting_scale
            * self.s.meeting_elasticity
            * mass**self.s.meeting_elasticity
            * average
        )
        composition = self.meeting_rate(mass) * (
            option @ distribution - option @ np.full_like(distribution, 1 / len(distribution))
        )
        residual_state = -self.s.congestion * mass * np.ones(self.s.n_types)
        return {"T": thickness, "C": composition, "G": residual_state}, metadata

    def response(self, w, channels="all"):
        values, _ = self.channel_advantages(w)
        keys = "TCG" if channels == "all" else channels
        if any(key not in values for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("channels must contain unique letters from T, C, G")
        index = sum((values[key] for key in keys), np.zeros(self.s.n_types))
        return expit(self.s.baseline + self.s.response_slope * index)

    def solve(self, initial=None, tol=1e-10, max_iter=5000, damping=0.55, require_convergence=False):
        self._solver_inputs(tol, max_iter, damping)
        waiting = np.full(self.s.n_types, 0.25) if initial is None else np.asarray(initial, dtype=float)
        if waiting.shape != (self.s.n_types,) or not np.all(np.isfinite(waiting)):
            raise ValueError("initial must be a finite vector with n_types entries")
        waiting = np.clip(waiting, 0.0, 1.0)
        converged = False
        for iteration in range(1, max_iter + 1):
            update = self.response(waiting)
            next_waiting = damping * update + (1.0 - damping) * waiting
            if np.max(np.abs(next_waiting - waiting)) < tol:
                waiting = next_waiting
                converged = True
                break
            waiting = next_waiting
        residual = float(np.max(np.abs(self.response(waiting) - waiting)))
        metadata = {"converged": converged, "iterations": iteration, "residual": residual}
        if require_convergence and not converged:
            raise ConvergenceError(f"waiting response did not converge; residual={residual:.3e}")
        return waiting, metadata

    def jacobian(self, w, channels="all", eps=1e-5):
        waiting = np.asarray(w, dtype=float)
        if waiting.shape != (self.s.n_types,) or not np.all(np.isfinite(waiting)) or eps <= 0:
            raise ValueError("invalid state or finite-difference step")
        jacobian = np.empty((self.s.n_types, self.s.n_types))
        for column in range(self.s.n_types):
            step = np.zeros(self.s.n_types)
            step[column] = eps
            jacobian[:, column] = (
                self.response(waiting + step, channels) - self.response(waiting - step, channels)
            ) / (2 * eps)
        return jacobian

    def jacobian_decomposition(self, w):
        """Symmetric Shapley attribution of nonlinear channel interactions."""
        names = ("T", "C", "G")
        maps = {}
        for size in range(4):
            for subset in combinations(names, size):
                key = "".join(subset)
                maps[frozenset(subset)] = self.jacobian(w, channels=key)
        parts = {}
        for name in names:
            contribution = np.zeros_like(maps[frozenset()])
            others = [item for item in names if item != name]
            for size in range(3):
                weight = factorial(size) * factorial(2 - size) / factorial(3)
                for subset in combinations(others, size):
                    coalition = frozenset(subset)
                    contribution += weight * (maps[coalition | {name}] - maps[coalition])
            parts[name] = contribution
        base = maps[frozenset()]
        total = maps[frozenset(names)]
        reconstruction = total - base - sum(parts.values())
        return {
            **parts,
            "base": base,
            "interaction_allocation": "symmetric Shapley attribution",
            "reconstruction_residual": reconstruction,
        }


def bellman_resolvent(value_derivative, direct_shock, condition_limit=1e12):
    matrix = np.asarray(value_derivative, dtype=float)
    shock = np.asarray(direct_shock, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1] or shock.shape != (matrix.shape[0],):
        raise ValueError("incompatible resolvent dimensions")
    system = np.eye(matrix.shape[0]) - matrix
    if np.linalg.cond(system) > condition_limit:
        raise np.linalg.LinAlgError("Bellman resolvent is singular or too ill-conditioned")
    return np.linalg.solve(system, shock)


def neumann_resolvent(operator, shock, rounds=100):
    matrix = np.asarray(operator, dtype=float)
    term = np.asarray(shock, dtype=float)
    if rounds < 0 or matrix.shape != (len(term), len(term)):
        raise ValueError("invalid Neumann-series inputs")
    output = term.copy()
    for _ in range(rounds):
        term = matrix @ term
        output += term
    return output
