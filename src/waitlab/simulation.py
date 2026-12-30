"""Synthetic nonlinear two-sided stochastic market simulations."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SimulationConfig:
    periods: int = 300
    arrivals_per_side: int = 35
    initial_agents_per_side: int = 100
    departure_probability: float = 0.03
    meeting_fraction: float = 0.35
    information: float = 0.7

    def validate(self):
        if not isinstance(self.periods, int) or self.periods < 1:
            raise ValueError("periods must be positive")
        if self.arrivals_per_side < 0 or self.initial_agents_per_side < 0:
            raise ValueError("agent counts must be nonnegative")
        if not 0 <= self.departure_probability <= 1 or not 0 <= self.meeting_fraction <= 1:
            raise ValueError("probabilities and fractions must lie in [0, 1]")
        if not np.isfinite(self.information) or self.information < 0:
            raise ValueError("information must be finite and nonnegative")


class MarketSimulator:
    def __init__(self, config=None, seed=12345):
        self.c = SimulationConfig() if config is None else config
        self.c.validate()
        self.rng = np.random.default_rng(seed)

    def _agents(self, n, side, period):
        return pd.DataFrame({"side": side, "type": self.rng.beta(2, 2, n), "cost": self.rng.uniform(0, 1, n), "arrival": period})

    def run(self, shock=None):
        if shock is not None and not isinstance(shock, dict):
            raise ValueError("shock must be a mapping or None")
        shock = {} if shock is None else shock
        pools = {side: self._agents(self.c.initial_agents_per_side, side, 0) for side in "AB"}
        rows = []
        for period in range(self.c.periods):
            for side in "AB":
                pools[side] = pd.concat([pools[side], self._agents(self.rng.poisson(self.c.arrivals_per_side), side, period)], ignore_index=True)
            matches = 0
            possible = min(len(pools["A"]), len(pools["B"]))
            meetings = min(possible, int(self.c.meeting_fraction * possible))
            if meetings:
                a_index = self.rng.choice(len(pools["A"]), meetings, False)
                b_index = self.rng.choice(len(pools["B"]), meetings, False)
                side_a, side_b = pools["A"].iloc[a_index], pools["B"].iloc[b_index]
                signal = side_a.type.to_numpy() * side_b.type.to_numpy() + self.rng.normal(0, max(0.03, 0.3 / (1 + self.c.information)), meetings)
                threshold = 0.22 + 0.20 * (side_a.cost.to_numpy() + side_b.cost.to_numpy())
                accepted = signal >= threshold
                if shock.get("period") == period:
                    retention = float(shock.get("retention", 0.5))
                    if not 0 <= retention <= 1:
                        raise ValueError("shock retention must lie in [0, 1]")
                    target = side_b.type.to_numpy() >= float(shock.get("type_min", 0.7))
                    accepted &= ~(target & (self.rng.random(meetings) < retention))
                pools["A"] = pools["A"].drop(side_a.index[accepted])
                pools["B"] = pools["B"].drop(side_b.index[accepted])
                matches = int(accepted.sum())
            exits = 0
            for side in "AB":
                leave = self.rng.random(len(pools[side])) < self.c.departure_probability
                exits += int(leave.sum())
                pools[side] = pools[side].loc[~leave].reset_index(drop=True)
            rows.append({"period": period, "pool_A": len(pools["A"]), "pool_B": len(pools["B"]), "mean_type_A": float(pools["A"].type.mean()) if len(pools["A"]) else np.nan, "mean_type_B": float(pools["B"].type.mean()) if len(pools["B"]) else np.nan, "empty_pool": not len(pools["A"]) or not len(pools["B"]), "matches": matches, "exits": exits, "synthetic": True})
        return pd.DataFrame(rows)


def basin_experiment(model, initial_states, steps=500, dt=0.03):
    if steps < 1 or dt <= 0:
        raise ValueError("steps and dt must be positive")
    rows = []
    for initial in initial_states:
        state = float(initial)
        for _ in range(steps):
            state = float(np.clip(state + dt * model.adjustment(state), 0, 1))
        rows.append({"initial": initial, "terminal": state, "synthetic": True})
    return pd.DataFrame(rows)


def shock_response_experiment(model, direction, magnitudes=(0.001, 0.01, 0.05, 0.1), tol=1e-10):
    if not np.isfinite(tol) or tol <= 0:
        raise ValueError("tol must be positive and finite")
    base, base_metadata = model.solve(require_convergence=True)
    vector = np.asarray(direction, dtype=float)
    if vector.shape != base.shape or not np.all(np.isfinite(vector)) or np.linalg.norm(vector) == 0:
        raise ValueError("direction must be a finite nonzero vector matching the state")
    J = model.jacobian(base)
    system = np.eye(len(base)) - J
    condition = float(np.linalg.cond(system))
    if condition > 1e12:
        raise np.linalg.LinAlgError("I-J is singular or too ill-conditioned")
    linear_unit = np.linalg.solve(system, vector)
    rows = []
    for magnitude in magnitudes:
        if magnitude <= 0 or not np.isfinite(magnitude):
            raise ValueError("shock magnitudes must be positive and finite")
        state, boundary = base.copy(), False
        for iteration in range(1, 5001):
            raw = model.response(state) + magnitude * vector
            boundary |= bool(np.any((raw <= 0) | (raw >= 1)))
            update = np.clip(raw, 0, 1)
            next_state = 0.55 * update + 0.45 * state
            small_step = np.max(np.abs(next_state - state)) < tol
            state = next_state
            if small_step and np.max(np.abs(np.clip(model.response(state) + magnitude * vector, 0, 1) - state)) <= tol:
                break
        residual = float(np.max(np.abs(np.clip(model.response(state) + magnitude * vector, 0, 1) - state)))
        converged = bool(np.isfinite(residual) and residual <= tol)
        actual, predicted = state - base, magnitude * linear_unit
        rows.append({"magnitude": magnitude, "linear_norm": float(np.linalg.norm(predicted)), "nonlinear_norm": float(np.linalg.norm(actual)), "approximation_error": float(np.linalg.norm(actual - predicted)), "converged": converged, "iterations": iteration, "residual": residual, "boundary_contact": boundary, "condition_number": condition, "base_converged": base_metadata["converged"], "synthetic": True})
    return pd.DataFrame(rows)
