import numpy as np

from waitlab.identification import (
    bootstrap_response,
    estimate_response,
    generate_experiment,
    low_rank,
    monte_carlo,
)
from waitlab.operator import ComputationalSpecification, WaitingResponseModel
from waitlab.policy import cheapest_stabilizing, counterfactual


def test_synthetic_recovery():
    J=np.array([[.4,-.1],[.2,.3]]); Z,Y=generate_experiment(J,n=10000,seed=3); e=estimate_response(Z,Y,J); assert np.sqrt(np.mean((e.estimated_J-J)**2))<.02
    assert low_rank(J,1).shape==J.shape and len(bootstrap_response(Z[:1000],Y[:1000],20)["eigenvalues"])==20
    assert len(monte_carlo(J,(300,),3))==1
def test_policy_lab_runs():
    s=ComputationalSpecification(n_types=5); rows=counterfactual(WaitingResponseModel,s,["waiting_charge"]); assert len(rows)==2 and all(r["computational"] for r in rows)
    cheapest_stabilizing(WaitingResponseModel,s,["waiting_charge"],grid=[0,.2])

