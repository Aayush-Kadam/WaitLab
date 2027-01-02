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


def map_fold_diagnostics(response, state, parameter, parameter_step=1e-5, state_step=1e-4,
                         *, root_tol=1e-10):
    """Root-gated numerical necessary fold evidence for Phi(w,k)=w-T(w,k).

    Off-root input is rejected. FoldDiagnostics.residual remains the spectral
    eigenpair residual, not the fixed-point residual. This is not a proof.
    """
    def real_array(value):
        raw = np.asarray(value)
        if raw.dtype.kind not in "iuf" or not np.all(np.isfinite(raw)):
            raise ValueError("expected finite real numeric input")
        out = raw.astype(float)
        if not np.all(np.isfinite(out)):
            raise ValueError("input not representable as finite float")
        return out

    def scalar(value, positive=False):
        arr = real_array(value)
        if arr.ndim != 0 or (positive and not float(arr) > 0):
            raise ValueError("expected finite real scalar")
        return float(arr)

    state = real_array(state)
    if state.ndim != 1 or not state.size:
        raise ValueError("expected nonempty state vector")
    parameter = scalar(parameter)
    parameter_step = scalar(parameter_step, positive=True)
    state_step = scalar(state_step, positive=True)
    root_tol = scalar(root_tol, positive=True)

    def evaluate(w, k):
        out = real_array(response(w.copy(), k))
        if out.shape != state.shape:
            raise ValueError("response and state must have the same shape")
        return out

    def stencil(x, delta):
        plus, minus = x + delta, x - delta
        if (not np.all(np.isfinite(plus)) or not np.all(np.isfinite(minus))
                or np.array_equal(plus, x) or np.array_equal(minus, x)
                or np.array_equal(plus, minus)):
            raise ValueError("stencil not representably distinct and finite")
        return plus, minus

    base = evaluate(state, parameter)
    phi_0 = state - base
    if not np.all(np.isfinite(phi_0)) or np.max(np.abs(phi_0)) > root_tol:
        raise ValueError("not a fixed point within tolerance")
    n = len(state)
    J = np.empty((n, n))
    for j in range(n):
        direction = np.zeros(n)
        direction[j] = state_step
        wp, wm = stencil(state, direction)
        J[:, j] = (evaluate(wp, parameter) - evaluate(wm, parameter)) / (wp[j] - wm[j])
    mode = spectrum(J)
    right, left = mode["right"], mode["left"]
    if (abs(mode["nearest_to_one"].imag) > 1e-10
            or np.max(np.abs(np.imag(right))) > 1e-10
            or np.max(np.abs(np.imag(left))) > 1e-10
            or mode["separation"] <= 1e-7 * max(1.0, float(np.linalg.norm(J, ord=2)))):
        return fold_diagnostics(J), J
    right, left = np.real(right), np.real(left)
    kp, km = stencil(parameter, parameter_step)
    phi_plus = state - evaluate(state, kp)
    phi_minus = state - evaluate(state, km)
    phi_parameter = (phi_plus - phi_minus) / (kp - km)
    wp, wm = stencil(state, state_step * right)
    phi_r_plus = wp - evaluate(wp, parameter)
    phi_r_minus = wm - evaluate(wm, parameter)
    second = (phi_r_plus - 2 * phi_0 + phi_r_minus) / state_step**2
    transversality = scalar(left.T @ phi_parameter)
    curvature = scalar(left.T @ second)
    return fold_diagnostics(J, transversality, curvature), J


def comparative_static(J, T_alpha, condition_limit=1e12):
    matrix = _square_matrix(J)
    system = np.eye(matrix.shape[0]) - matrix
    if np.linalg.cond(system) > condition_limit:
        raise np.linalg.LinAlgError("I-J is singular or too ill-conditioned")
    return np.linalg.solve(system, np.asarray(T_alpha, dtype=float))
