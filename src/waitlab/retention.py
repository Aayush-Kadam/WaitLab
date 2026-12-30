"""Frozen-value marginal-retention accounting, Equations (6)-(9), (16)-(17)."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq


@dataclass(frozen=True)
class RetentionResult:
    thickness: np.ndarray
    composition: np.ndarray
    congestion: np.ndarray
    total: np.ndarray
    average_option: float


def _state(z, masses):
    types, weights = np.asarray(z, dtype=float), np.asarray(masses, dtype=float)
    if types.ndim != 1 or weights.shape != types.shape or not np.all(np.isfinite(types)):
        raise ValueError("z and masses must be finite one-dimensional arrays of equal length")
    if not np.all(np.isfinite(weights)) or np.any(weights < 0) or weights.sum() <= 0:
        raise ValueError("masses must be finite, nonnegative, and have positive total mass")
    return types, weights, float(weights.sum())


def decompose(z, masses, psi, meeting_rate, meeting_derivative, congestion_derivative):
    types, weights, mass = _state(z, masses)
    values = np.asarray(psi(types), dtype=float)
    if values.shape != types.shape or not np.all(np.isfinite(values)):
        raise ValueError("psi(z) must return one finite value per type")
    rate = float(meeting_rate(mass))
    derivative = float(meeting_derivative(mass))
    congestion = float(congestion_derivative(mass))
    if not np.all(np.isfinite([rate, derivative, congestion])) or rate <= 0:
        raise ValueError("meeting rate must be positive and all derivatives finite")
    average = float(np.dot(weights, values) / mass)
    thickness = np.full_like(types, derivative * average)
    composition = rate / mass * (values - average)
    congestion_term = np.full_like(types, -congestion)
    return RetentionResult(thickness, composition, congestion_term, thickness + composition + congestion_term, average)


def cutoff(bounds, average_option, N, psi_scalar, meeting_rate, meeting_derivative, congestion_derivative, tol=1e-10):
    lower, upper = map(float, bounds)
    if not np.isfinite([lower, upper, average_option, N, tol]).all() or lower >= upper or N <= 0 or tol <= 0:
        raise ValueError("invalid cutoff state or bounds")
    rate = float(meeting_rate(N))
    if not np.isfinite(rate) or rate <= 0:
        raise ValueError("meeting rate must be positive and finite")
    target = average_option + N / rate * (
        congestion_derivative(N) - meeting_derivative(N) * average_option
    )
    low_value, high_value = float(psi_scalar(lower)), float(psi_scalar(upper))
    if not np.isfinite([target, low_value, high_value]).all():
        raise ValueError("cutoff primitives must be finite")
    if high_value <= low_value:
        raise ValueError("a unique scalar cutoff requires strictly increasing endpoint values")
    low_gap, high_gap = low_value - target, high_value - target
    if abs(low_gap) <= tol:
        return lower
    if abs(high_gap) <= tol:
        return upper
    if low_gap * high_gap > 0:
        return None
    return float(brentq(lambda value: psi_scalar(value) - target, lower, upper, xtol=tol))


def complement_substitute_sets(z, total_effect):
    types = np.asarray(z, dtype=float)
    effect = np.asarray(total_effect, dtype=float)
    if types.shape != effect.shape or not np.all(np.isfinite(types)) or not np.all(np.isfinite(effect)):
        raise ValueError("z and total_effect must be finite with the same shape")
    neutral = np.isclose(effect, 0)
    return {
        "substitutes": types[(effect < 0) & ~neutral],
        "neutral": types[neutral],
        "complements": types[(effect > 0) & ~neutral],
    }


def information_polarization(z, masses, psi_kappa, meeting_rate):
    types, weights, mass = _state(z, masses)
    sensitivity = np.asarray(psi_kappa(types), dtype=float)
    rate = float(meeting_rate(mass))
    if sensitivity.shape != types.shape or not np.all(np.isfinite(sensitivity)) or not np.isfinite(rate) or rate <= 0:
        raise ValueError("invalid information-polarization primitives")
    average = np.dot(weights, sensitivity) / mass
    return rate / mass * (sensitivity - average)
