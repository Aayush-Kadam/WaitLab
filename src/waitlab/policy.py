"""Explicit computational policy counterfactuals; not general welfare claims."""

from dataclasses import replace

import numpy as np

from .spectral import spectrum


def apply_policy(spec, policy, intensity):
    if not np.isfinite(intensity) or intensity < 0:
        raise ValueError("policy intensity must be finite and nonnegative")
    changes = {
        "waiting_charge": {"baseline": spec.baseline - intensity},
        "visibility_cap": {"departure": spec.departure + intensity},
        "priority_adjustment": {"meeting_scale": spec.meeting_scale * (1 + intensity)},
        "coarser_disclosure": {"information": max(0.0, spec.information - intensity)},
        "immediate_match_subsidy": {"baseline": spec.baseline - intensity},
        "targeted_intervention": {"response_slope": max(0.01, spec.response_slope - intensity)},
    }
    if policy not in changes:
        raise ValueError(f"unknown policy {policy}")
    updated = replace(spec, **changes[policy])
    updated.validate()
    return updated


def _outcome(model_cls, spec, name, intensity):
    model = model_cls(spec)
    waiting, waiting_meta = model.solve(require_convergence=True)
    pool, pool_meta = model.stationary_pool(waiting, require_convergence=True)
    return {
        "policy": name,
        "intensity": float(intensity),
        "mean_waiting": float(waiting.mean()),
        "pool_mass": float(pool.sum()),
        "spectral_radius": spectrum(model.jacobian(waiting))["spectral_radius"],
        "converged": waiting_meta["converged"] and pool_meta["converged"],
        "computational": True,
    }


def counterfactual(model_cls, spec, policies, intensity=0.1):
    rows = [_outcome(model_cls, spec, "baseline", 0.0)]
    rows.extend(_outcome(model_cls, apply_policy(spec, name, intensity), name, intensity) for name in policies)
    return rows


def cheapest_stabilizing(model_cls, spec, policy_names, costs=None, margin=0.02, grid=None):
    if not 0 <= margin < 1:
        raise ValueError("margin must lie in [0, 1)")
    costs = {name: 1.0 for name in policy_names} if costs is None else dict(costs)
    if set(costs) != set(policy_names) or any(not np.isfinite(v) or v < 0 for v in costs.values()):
        raise ValueError("costs must provide one finite nonnegative weight per policy")
    values = np.linspace(0, 0.8, 81) if grid is None else np.asarray(grid, dtype=float)
    if values.ndim != 1 or not len(values) or not np.all(np.isfinite(values)) or np.any(values < 0):
        raise ValueError("grid must be a nonempty finite nonnegative vector")
    candidates = []
    for policy in policy_names:
        for intensity in np.unique(values):
            outcome = _outcome(model_cls, apply_policy(spec, policy, float(intensity)), policy, intensity)
            if outcome["spectral_radius"] < 1 - margin:
                outcome["declared_cost"] = float(costs[policy] * intensity)
                candidates.append(outcome)
    return min(candidates, key=lambda row: (row["declared_cost"], row["intensity"], row["policy"])) if candidates else None
