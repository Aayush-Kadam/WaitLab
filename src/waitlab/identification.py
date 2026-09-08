"""Synthetic randomized-retention experiments for recovering a local J."""

from dataclasses import dataclass

import numpy as np

from .spectral import spectrum


@dataclass(frozen=True)
class RecoveryResult:
    true_J: np.ndarray
    estimated_J: np.ndarray
    standard_errors: np.ndarray
    n: int
    rank: int
    condition_number: float
    covariance: str = "iid_homoskedastic"


def generate_experiment(J, n=5000, shock_sd=0.08, noise_sd=0.03, seed=12345):
    matrix = np.asarray(J, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1] or not np.all(np.isfinite(matrix)):
        raise ValueError("J must be a finite square matrix")
    if not isinstance(n, int) or n <= matrix.shape[0] + 1 or shock_sd <= 0 or noise_sd < 0:
        raise ValueError("experiment requires n>k+1, positive shocks, and nonnegative noise")
    rng = np.random.default_rng(seed)
    shocks = rng.normal(0, shock_sd, (n, matrix.shape[0]))
    responses = shocks @ matrix.T + rng.normal(0, noise_sd, (n, matrix.shape[0]))
    return shocks, responses


def estimate_response(Z, Y, true_J=None):
    shocks, responses = np.asarray(Z, dtype=float), np.asarray(Y, dtype=float)
    if shocks.ndim != 2 or responses.ndim != 2 or len(shocks) != len(responses):
        raise ValueError("Z and Y must be two-dimensional with equal row counts")
    if responses.shape[1] != shocks.shape[1] or not np.all(np.isfinite(shocks)) or not np.all(np.isfinite(responses)):
        raise ValueError("Z and Y must be finite and have the same number of columns")
    design = np.column_stack([np.ones(len(shocks)), shocks])
    if len(shocks) <= design.shape[1]:
        raise ValueError("need more observations than fitted coefficients")
    coefficients, _, rank, singular_values = np.linalg.lstsq(design, responses, rcond=None)
    if rank < design.shape[1]:
        raise np.linalg.LinAlgError("retention-shock design is rank deficient")
    fitted = design @ coefficients
    residuals = responses - fitted
    sigma2 = np.sum(residuals**2, axis=0) / (len(shocks) - design.shape[1])
    covariance_base = np.linalg.pinv(design.T @ design, hermitian=True)
    standard_errors = np.sqrt(sigma2[:, None] * np.diag(covariance_base)[None, 1:])
    estimate = coefficients[1:].T
    truth = np.full_like(estimate, np.nan) if true_J is None else np.asarray(true_J, dtype=float)
    if truth.shape != estimate.shape:
        raise ValueError("true_J must match the estimated matrix shape")
    condition = float(singular_values[0] / singular_values[-1])
    return RecoveryResult(truth, estimate, standard_errors, len(shocks), rank, condition)


def _aligned_mode(matrix, baseline):
    values, vectors = np.linalg.eig(matrix)
    baseline_value, baseline_vector = baseline
    unit_base = baseline_vector / np.linalg.norm(baseline_vector)
    scores = []
    for index, value in enumerate(values):
        vector = vectors[:, index] / np.linalg.norm(vectors[:, index])
        overlap = abs(np.vdot(unit_base, vector))
        distance = abs(value - baseline_value) / max(1.0, abs(baseline_value))
        scores.append(overlap - distance)
    index = int(np.argmax(scores))
    return values[index], float(scores[index])


def bootstrap_response(Z, Y, reps=200, seed=12345, baseline_J=None):
    if not isinstance(reps, int) or reps < 2:
        raise ValueError("reps must be an integer of at least two")
    shocks, responses = np.asarray(Z), np.asarray(Y)
    reference = estimate_response(shocks, responses).estimated_J if baseline_J is None else np.asarray(baseline_J)
    reference_mode = spectrum(reference)
    baseline = (reference_mode["nearest_to_one"], reference_mode["right"])
    rng = np.random.default_rng(seed)
    matrices, eigenvalues, scores = [], [], []
    for _ in range(reps):
        indices = rng.integers(0, len(shocks), len(shocks))
        estimate = estimate_response(shocks[indices], responses[indices]).estimated_J
        value, score = _aligned_mode(estimate, baseline)
        matrices.append(estimate)
        eigenvalues.append(value)
        scores.append(score)
    eigenvalues = np.asarray(eigenvalues)
    real_mask = np.abs(eigenvalues.imag) <= 1e-8
    interval = np.quantile(eigenvalues.real[real_mask], [0.025, 0.975]) if real_mask.any() else None
    return {
        "matrices": np.asarray(matrices),
        "eigenvalues": eigenvalues,
        "real_mode_fraction": float(real_mask.mean()),
        "match_scores": np.asarray(scores),
        "ci": interval,
        "label": "synthetic bootstrap; mode matched to baseline eigenpair",
    }


def low_rank(J, rank):
    matrix = np.asarray(J, dtype=float)
    if matrix.ndim != 2 or not isinstance(rank, int) or not 1 <= rank <= min(matrix.shape):
        raise ValueError("rank must be between one and min(J.shape)")
    left, singular, right = np.linalg.svd(matrix, full_matrices=False)
    return (left[:, :rank] * singular[:rank]) @ right[:rank]


def monte_carlo(J, sample_sizes=(500, 2000, 10000), reps=50, seed=12345):
    rows = []
    matrix = np.asarray(J, dtype=float)
    if reps < 1:
        raise ValueError("reps must be positive")
    for n in sample_sizes:
        estimates = [
            estimate_response(*generate_experiment(matrix, n=n, seed=seed + 1000 * n + rep)).estimated_J
            for rep in range(reps)
        ]
        errors = np.asarray(estimates) - matrix
        nonzero = matrix != 0
        sign_recovery = np.mean(np.sign(np.asarray(estimates)[:, nonzero]) == np.sign(matrix[nonzero])) if nonzero.any() else np.nan
        rows.append({
            "n": n,
            "bias": float(errors.mean()),
            "rmse": float(np.sqrt(np.mean(errors**2))),
            "sign_recovery_nonzero": float(sign_recovery),
            "synthetic": True,
        })
    return rows
