import numpy as np
import pytest

from waitlab.benchmark import BenchmarkModel, BenchmarkParameters
from waitlab.operator import ComputationalSpecification, ConvergenceError, WaitingResponseModel
from waitlab.retention import complement_substitute_sets
from waitlab.simulation import shock_response_experiment


def test_tiny_damping_cannot_certify_an_unsolved_stationary_pool():
    model = WaitingResponseModel(ComputationalSpecification(n_types=4))
    waiting = np.zeros(4)
    _, metadata = model.stationary_pool(waiting, damping=1e-15, max_iter=1)
    assert metadata["residual"] > 0.4
    assert not metadata["converged"]
    with pytest.raises(ConvergenceError):
        model.stationary_pool(waiting, damping=1e-15, max_iter=1, require_convergence=True)


def test_tiny_damping_cannot_certify_an_unsolved_waiting_fixed_point():
    model = WaitingResponseModel(ComputationalSpecification(n_types=4))
    waiting, metadata = model.solve(initial=np.zeros(4), damping=1e-15, max_iter=1)
    assert metadata["residual"] == pytest.approx(np.max(np.abs(model.response(waiting) - waiting)))
    assert metadata["residual"] > 0.2
    assert not metadata["converged"]
    with pytest.raises(ConvergenceError):
        model.solve(initial=np.zeros(4), damping=1e-15, max_iter=1, require_convergence=True)


def test_nominal_solvers_and_shock_convergence_mean_true_residual():
    model = WaitingResponseModel(ComputationalSpecification(n_types=4))
    waiting, wait_info = model.solve(tol=1e-10, require_convergence=True)
    _, pool_info = model.stationary_pool(waiting, tol=1e-11, require_convergence=True)
    assert wait_info["converged"] and wait_info["residual"] <= 1e-10
    assert pool_info["converged"] and pool_info["residual"] <= 1e-11
    responses = shock_response_experiment(model, np.eye(4)[1], magnitudes=(0.001, 0.02), tol=1e-10)
    assert responses.converged.all() and (responses.residual <= 1e-10).all()


def test_neutral_tolerance_produces_disjoint_exhaustive_sets():
    groups = complement_substitute_sets(np.arange(5), [-0.1, -1e-12, 0.0, 1e-12, 0.1])
    assert groups["substitutes"].tolist() == [0]
    assert groups["neutral"].tolist() == [1, 2, 3]
    assert groups["complements"].tolist() == [4]
    assert sum(len(group) for group in groups.values()) == 5
    with pytest.raises(ValueError):
        complement_substitute_sets([0, 1], [0.0, np.nan])


@pytest.mark.parametrize("key,value", [("alpha", np.nan), ("eta", np.inf), ("tau", np.nan)])
def test_benchmark_rejects_nonfinite_primitives(key, value):
    with pytest.raises(ValueError, match="finite"):
        BenchmarkModel(BenchmarkParameters(**{key: value}))


def test_shock_rejects_nonfinite_tolerance():
    model = WaitingResponseModel(ComputationalSpecification(n_types=4))
    with pytest.raises(ValueError, match="tol"):
        shock_response_experiment(model, np.eye(4)[1], tol=np.nan)
