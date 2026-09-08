import numpy as np

from waitlab.operator import (
    ComputationalSpecification,
    WaitingResponseModel,
    bellman_resolvent,
    neumann_resolvent,
)
from waitlab.simulation import MarketSimulator, SimulationConfig, shock_response_experiment
from waitlab.spectral import fold_diagnostics


def test_fixed_points_and_decomposition():
    m=WaitingResponseModel(ComputationalSpecification(n_types=7)); w,meta=m.solve(); assert meta["converged"] and np.max(abs(w-m.response(w)))<1e-8
    pool,pmeta=m.stationary_pool(w); assert pmeta["converged"] and np.all(pool>0)
    parts=m.jacobian_decomposition(w); assert np.allclose(m.jacobian(w),parts["base"]+parts["T"]+parts["C"]+parts["G"],atol=1e-6)
def test_proposition_1_resolvent():
    A=np.array([[.2,.1],[0,.3]]); b=np.array([1.,2.]); assert np.allclose(bellman_resolvent(A,b),neumann_resolvent(A,b,100))
def test_stability_distinctions():
    J=np.diag([1.2,.2]); d=fold_diagnostics(J); assert d.invertible and not d.contraction and not d.fold_supported
def test_discretization_convergence():
    means=[]
    for n in (8,16,32):
        m=WaitingResponseModel(ComputationalSpecification(n_types=n)); means.append(m.solve()[0].mean())
    assert abs(means[-1]-means[-2])<abs(means[1]-means[0])+1e-3
def test_stochastic_and_shock_simulators():
    m=WaitingResponseModel(ComputationalSpecification(n_types=5)); out=shock_response_experiment(m,np.eye(5)[2],(.001,.05)); assert len(out)==2 and out.synthetic.all()
    paths=MarketSimulator(SimulationConfig(periods=4,arrivals_per_side=3,initial_agents_per_side=8),seed=2).run(); assert len(paths)==4 and paths.synthetic.all()
