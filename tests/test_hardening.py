import numpy as np
import pytest

from waitlab.benchmark import BenchmarkModel, BenchmarkParameters
from waitlab.identification import bootstrap_response, estimate_response, low_rank
from waitlab.operator import ComputationalSpecification, ConvergenceError, WaitingResponseModel
from waitlab.policy import apply_policy, cheapest_stabilizing
from waitlab.retention import cutoff, decompose, information_polarization
from waitlab.simulation import MarketSimulator, SimulationConfig, shock_response_experiment
from waitlab.spectral import eigenvalue_loading, fold_diagnostics, map_fold_diagnostics, spectrum


def test_exact_benchmark_fold_and_boundary_feasibility():
    base = BenchmarkModel(BenchmarkParameters())
    at = BenchmarkModel(BenchmarkParameters(eta=base.threshold()))
    roots = at.algebraic_roots()
    assert len(roots) == 2 and np.allclose(roots, at.fold_state())
    assert 0 < roots[0] < 1
    high = BenchmarkModel(BenchmarkParameters(eta=8.0))
    assert all(0 <= item["x"] <= 1 for item in high.equilibria())


@pytest.mark.parametrize("kwargs", [
    {"n_types": 1}, {"departure": 0}, {"arrival_rate": -1},
    {"meeting_elasticity": 1.1}, {"continuation_discount": 1},
])
def test_invalid_operator_specifications(kwargs):
    with pytest.raises(ValueError):
        WaitingResponseModel(ComputationalSpecification(**kwargs))


def test_solver_residual_and_strict_nonconvergence():
    model = WaitingResponseModel(ComputationalSpecification(n_types=5))
    state, metadata = model.solve()
    assert metadata["converged"] and metadata["residual"] < 1e-8
    assert np.max(np.abs(model.response(state) - state)) == pytest.approx(metadata["residual"])
    with pytest.raises(ConvergenceError):
        model.solve(max_iter=1, require_convergence=True)


def test_shapley_channel_reconstruction():
    model = WaitingResponseModel(ComputationalSpecification(n_types=5))
    state, _ = model.solve()
    parts = model.jacobian_decomposition(state)
    reconstructed = parts["base"] + parts["T"] + parts["C"] + parts["G"]
    assert np.allclose(model.jacobian(state), reconstructed, atol=1e-8)
    assert np.max(np.abs(parts["reconstruction_residual"])) < 1e-8


def test_complex_spectral_pair_and_loading_finite_difference():
    rotation = np.array([[0.8, -0.3], [0.3, 0.8]])
    result = spectrum(rotation)
    assert np.iscomplex(result["nearest_to_one"])
    assert result["pairing"] == pytest.approx(1)
    base = np.array([[0.7, 0.2], [0.1, 0.4]])
    perturbation = np.array([[0.1, -0.05], [0.02, 0.03]])
    mode = spectrum(base)
    analytic = eigenvalue_loading(perturbation, mode["left"], mode["right"])
    step = 1e-6
    numerical = (spectrum(base + step * perturbation)["nearest_to_one"] - spectrum(base - step * perturbation)["nearest_to_one"]) / (2 * step)
    assert analytic == pytest.approx(numerical, rel=1e-5)


def test_fold_diagnostics_reject_shortcuts_and_accept_normal_form():
    assert not fold_diagnostics(np.diag([-1.0, 0.2]), 1.0, 1.0).fold_supported
    assert not fold_diagnostics(np.eye(2), 1.0, 1.0).fold_supported

    def response(state, parameter):
        return np.array([state[0] + parameter + state[0] ** 2])

    diagnostics, _ = map_fold_diagnostics(response, np.array([0.0]), 0.0)
    assert diagnostics.fold_supported
    assert diagnostics.transversality == pytest.approx(-1, rel=1e-5)
    assert diagnostics.curvature == pytest.approx(-2, rel=1e-4)


def test_retention_boundaries_and_empty_mass():
    with pytest.raises(ValueError):
        decompose([0, 1], [0, 0], lambda z: z, lambda n: n, lambda n: 1, lambda n: 0)
    with pytest.raises(ValueError):
        information_polarization([0, 1], [0, 0], lambda z: z, lambda n: n)
    with pytest.raises(ValueError):
        cutoff((0, 1), 0.5, 1, lambda z: -z, lambda n: 1, lambda n: 0, lambda n: 0)


def test_identification_rank_and_mode_tracking():
    shocks = np.ones((20, 2))
    with pytest.raises(np.linalg.LinAlgError):
        estimate_response(shocks, shocks)
    with pytest.raises(ValueError):
        low_rank(np.eye(2), 0)
    rng = np.random.default_rng(2)
    Z = rng.normal(size=(500, 2))
    J = np.array([[0.8, 0.0], [0.0, -0.2]])
    Y = Z @ J.T + rng.normal(0, 0.01, (500, 2))
    result = bootstrap_response(Z, Y, reps=10, baseline_J=J)
    assert len(result["eigenvalues"]) == 10 and result["real_mode_fraction"] == 1


def test_policy_grid_validation_and_global_grid_search():
    spec = ComputationalSpecification(n_types=4)
    with pytest.raises(ValueError):
        apply_policy(spec, "waiting_charge", -0.1)
    result = cheapest_stabilizing(WaitingResponseModel, spec, ["waiting_charge"], grid=[0.2, 0.0, 0.1])
    assert result is None or result["intensity"] in {0.0, 0.1, 0.2}


def test_simulation_edges_and_shock_metadata():
    config = SimulationConfig(periods=2, arrivals_per_side=0, initial_agents_per_side=0, departure_probability=1)
    output = MarketSimulator(config, seed=1).run()
    assert output.empty_pool.all() and output.synthetic.all()
    model = WaitingResponseModel(ComputationalSpecification(n_types=4))
    comparison = shock_response_experiment(model, np.eye(4)[1], magnitudes=(0.001, 0.002))
    assert comparison.converged.all() and (comparison.residual < 1e-8).all()
    assert comparison.iloc[0].approximation_error < comparison.iloc[1].approximation_error
