import numpy as np

from waitlab.benchmark import BenchmarkModel, BenchmarkParameters


def model_at(eta): return BenchmarkModel(BenchmarkParameters(alpha=.08,rho=.12,eta=eta,L=.25,pi=1,cbar=.55))
def test_proposition_5_fold_and_roots():
    m=model_at(1); threshold=m.threshold(); assert model_at(threshold*.99).algebraic_roots()==[]
    at=model_at(threshold); assert np.isclose(at.algebraic_roots()[0],at.fold_state())
    above=model_at(threshold*1.2); roots=above.algebraic_roots(); assert len(roots)==2 and 0<roots[0]<roots[1]
def test_proposition_6_branch_stability():
    m=model_at(model_at(1).threshold()*1.2); lo,hi=m.algebraic_roots(); assert m.adjustment_derivative(lo)>0 and m.adjustment_derivative(hi)<0
def test_proposition_7_welfare_condition():
    m=model_at(1); cutoff=2*m.p.rho*m.p.L/m.p.cbar; assert m.welfare_change(cutoff*.9)<0 and m.welfare_change(cutoff*1.1)>0
def test_proposition_8_charge():
    m=model_at(model_at(1).threshold()*1.3); tc=m.critical_charge(); assert m.with_policy(tau=tc+1e-6).algebraic_roots()==[]

