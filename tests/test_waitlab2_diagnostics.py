"""Additive diagnostics: historical benchmark remains unchanged."""
import numpy as np
import pytest

from waitlab.benchmark import BenchmarkModel, BenchmarkParameters


def test_projected_boundary_and_distinct_stability():
    model = BenchmarkModel(BenchmarkParameters(pi=1, L=.1, cbar=.1, rho=2,
                                               alpha=.01, eta=2.12625))
    assert np.isclose(model.adjustment(0), -.21)
    assert model.projected_adjustment(0) == 0
    assert model.projected_adjustment(1) <= 0
    lo, hi = model.algebraic_roots()
    assert np.allclose([lo, hi], [.0125, .8])
    low, high = model.interior_stability(lo), model.interior_stability(hi)
    assert low['continuous_stable'] is False and low['discrete_stable'] is False
    assert high['continuous_stable'] is True and high['discrete_stable'] is False
    assert high['response_slope'] == pytest.approx(-17.375)
    assert high['continuous_slope'] == pytest.approx(-18.375)


def test_nonhyperbolic_margins_are_inconclusive():
    base = BenchmarkModel(BenchmarkParameters())
    fold = base.with_policy(eta=base.threshold())
    out = fold.interior_stability(fold.fold_state())
    assert out['response_slope'] == pytest.approx(1)
    assert out['continuous_stable'] is None and out['discrete_stable'] is None
    flip = BenchmarkModel(BenchmarkParameters(pi=1, L=.2, cbar=1, rho=5/3,
                                              alpha=.2, eta=10/3))
    out = flip.interior_stability(.8)
    assert out['response_slope'] == pytest.approx(-1)
    assert out['continuous_stable'] is True and out['discrete_stable'] is None


@pytest.mark.parametrize('x', [-.01, 1.01, float('inf'), float('nan'), [0, 1.1]])
def test_bad_projected_state(x):
    with pytest.raises(ValueError):
        BenchmarkModel(BenchmarkParameters()).projected_adjustment(x)


@pytest.mark.parametrize('x', [0, 1, .01, float('nan'), float('inf')])
def test_noninterior_or_nonfixed_state(x):
    with pytest.raises(ValueError):
        BenchmarkModel(BenchmarkParameters()).interior_stability(x)


@pytest.mark.parametrize('tolerance', [0, -1, float('nan'), float('inf')])
def test_bad_stability_tolerance(tolerance):
    model = BenchmarkModel(BenchmarkParameters(pi=1, L=.1, cbar=.1, rho=2,
                                               alpha=.01, eta=2.12625))
    with pytest.raises(ValueError):
        model.interior_stability(.8, tolerance)


def test_constrained_charge_upper_edge_and_policy_independence():
    model = BenchmarkModel(BenchmarkParameters(pi=1, L=.2, cbar=.5, rho=.1,
                                               alpha=.05, eta=100))
    charge, argmax = model.constrained_charge()
    assert argmax == 1
    assert charge == pytest.approx(82.66333333333333)
    assert charge < model.critical_charge()
    assert model.with_policy(tau=5).constrained_charge() == pytest.approx((charge, argmax))
    assert model.with_policy(tau=charge).projected_adjustment(1) == pytest.approx(0)
    assert model.with_policy(tau=charge + 1e-6).projected_adjustment(1) < 0


def test_constrained_charge_interior_fold():
    baseline = BenchmarkModel(BenchmarkParameters())
    model = baseline.with_policy(eta=baseline.threshold()*1.3)
    charge, x = model.constrained_charge()
    assert 0 < x < 1 and charge > 0
    assert charge == pytest.approx(model.critical_charge())
    at = model.with_policy(tau=charge)
    assert at.projected_adjustment(x) == pytest.approx(0)
    assert at.interior_stability(x)['continuous_stable'] is None
    assert model.with_policy(tau=charge+1e-6).projected_adjustment(x) < 0


def test_constrained_charge_zero_lower_edge():
    model = BenchmarkModel(BenchmarkParameters(alpha=1, eta=.001))
    assert model.constrained_charge() == (0, 0)
    assert np.all(model.projected_adjustment(np.linspace(1e-6, 1, 501)) < 0)


def test_projected_euler_invariance_for_convex_step():
    model = BenchmarkModel(BenchmarkParameters())
    grid = np.linspace(0, 1, 501)
    d = model.projected_adjustment(grid)
    for step in (0, .01, .3, 1):
        next_state = grid + step*d
        assert np.all((next_state >= 0) & (next_state <= 1))


@pytest.mark.parametrize('tau', [0, 5, 1e8, 1e16, 1e20, np.finfo(float).max])
@pytest.mark.parametrize('params', [
    BenchmarkParameters(pi=1, L=.2, cbar=.5, rho=.1, alpha=.05, eta=100),
    BenchmarkParameters(eta=1.2),
    BenchmarkParameters(alpha=1, eta=.001),
])
def test_charge_independence_without_cancellation(tau, params):
    model = BenchmarkModel(params)
    expected = model.constrained_charge()
    charged = model.with_policy(tau=tau).constrained_charge()
    assert np.all(np.isfinite(charged))
    assert charged == expected
