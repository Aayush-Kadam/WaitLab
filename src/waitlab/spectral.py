"""Spectral, resolvent, and conservative fold diagnostics."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FoldDiagnostics:
    eigenvalue: complex
    near_real_plus_one: bool
    algebraically_simple: bool
    invertible: bool
    contraction: bool
    transversality: float | None
    curvature: float | None
    fold_supported: bool
    condition_number: float
    separation: float
    residual: float


def _square_matrix(matrix):
    value = np.asarray(matrix, dtype=float)
    if value.ndim != 2 or value.shape[0] != value.shape[1] or not np.all(np.isfinite(value)):
        raise ValueError("expected a finite square matrix")
    return value


def spectrum(J):
    """Return eigenvalues and a consistently normalized mode nearest +1."""
    matrix = _square_matrix(J)
    values, right_vectors = np.linalg.eig(matrix)
    left_values, left_vectors = np.linalg.eig(matrix.T)
    index = int(np.argmin(np.abs(values - 1.0)))
    eigenvalue = values[index]
    right = right_vectors[:, index]
    left_index = int(np.argmin(np.abs(left_values - eigenvalue)))
    left = left_vectors[:, left_index]
    pairing = left.T @ right
    if abs(pairing) <= 100 * np.finfo(float).eps:
        raise np.linalg.LinAlgError("left/right eigenvector pairing is numerically singular")
    left = left / pairing
    distances = np.abs(values - eigenvalue)
    distances[index] = np.inf
    separation = float(np.min(distances)) if len(values) > 1 else np.inf
    residual = float(np.linalg.norm(matrix @ right - eigenvalue * right))
    return {
        "eigenvalues": values,
        "spectral_radius": float(np.max(np.abs(values))),
        "nearest_to_one": eigenvalue,
        "critical": eigenvalue,  # compatibility alias; not a fold verdict
        "right": right,
        "left": left,
        "pairing": left.T @ right,
        "separation": separation,
        "residual": residual,
    }


def eigenvalue_loading(J_kappa, left, right):
    """Structural derivative for a simple mode using the transpose pairing."""
    loading = np.asarray(left).T @ np.asarray(J_kappa) @ np.asarray(right)
    return np.real_if_close(loading).item()


def fold_diagnostics(J, transversality=None, curvature=None, tol=1e-7):
    """Assess necessary fold evidence; supplied projections must be independently justified."""
    matrix = _square_matrix(J)
    result = spectrum(matrix)
    values = result["eigenvalues"]
    eigenvalue = result["nearest_to_one"]
    scale = max(1.0, float(np.linalg.norm(matrix, ord=2)))
    threshold = tol * scale
    near = abs(eigenvalue.real - 1.0) <= threshold and abs(eigenvalue.imag) <= threshold
    multiplicity = int(np.count_nonzero(np.abs(values - eigenvalue) <= threshold))
    simple = multiplicity == 1 and result["separation"] > threshold
    system = np.eye(matrix.shape[0]) - matrix
    singular_values = np.linalg.svd(system, compute_uv=False)
    smallest = float(singular_values[-1])
    condition = float(np.inf if smallest == 0 else singular_values[0] / smallest)
    invertible = smallest > threshold
    trans_ok = transversality is not None and abs(transversality) > threshold
    curvature_ok = curvature is not None and abs(curvature) > threshold
    supported = bool(near and simple and not invertible and trans_ok and curvature_ok)
    return FoldDiagnostics(
        eigenvalue=eigenvalue,
        near_real_plus_one=bool(near),
        algebraically_simple=bool(simple),
        invertible=bool(invertible),
        contraction=result["spectral_radius"] < 1.0 - threshold,
        transversality=transversality,
        curvature=curvature,
        fold_supported=supported,
        condition_number=condition,
        separation=result["separation"],
        residual=result["residual"],
    )


def map_fold_diagnostics(response, state, parameter, parameter_step=1e-5, state_step=1e-4):
    """Compute finite-dimensional fold projections for Phi(w,k)=w-T(w,k)."""
    state = np.asarray(state, dtype=float)
    base = np.asarray(response(state, parameter), dtype=float)
    if base.shape != state.shape:
        raise ValueError("response and state must have the same shape")
    n = len(state)
    J = np.empty((n, n))
    for j in range(n):
        direction = np.zeros(n)
        direction[j] = state_step
        J[:, j] = (
            np.asarray(response(state + direction, parameter))
            - np.asarray(response(state - direction, parameter))
        ) / (2 * state_step)
    mode = spectrum(J)
    right, left = mode["right"], mode["left"]
    phi_plus = state - np.asarray(response(state, parameter + parameter_step))
    phi_minus = state - np.asarray(response(state, parameter - parameter_step))
    phi_parameter = (phi_plus - phi_minus) / (2 * parameter_step)
    phi_0 = state - base
    phi_r_plus = state + state_step * right - np.asarray(
        response(state + state_step * right, parameter)
    )
    phi_r_minus = state - state_step * right - np.asarray(
        response(state - state_step * right, parameter)
    )
    second = (phi_r_plus - 2 * phi_0 + phi_r_minus) / state_step**2
    transversality = np.real_if_close(left.T @ phi_parameter).item()
    curvature = np.real_if_close(left.T @ second).item()
    diagnostics = fold_diagnostics(J, transversality, curvature)
    return diagnostics, J


def comparative_static(J, T_alpha, condition_limit=1e12):
    matrix = _square_matrix(J)
    system = np.eye(matrix.shape[0]) - matrix
    if np.linalg.cond(system) > condition_limit:
        raise np.linalg.LinAlgError("I-J is singular or too ill-conditioned")
    return np.linalg.solve(system, np.asarray(T_alpha, dtype=float))
