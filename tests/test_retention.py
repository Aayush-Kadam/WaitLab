import numpy as np

from waitlab.retention import cutoff, decompose, information_polarization


def test_lemma_2_equals_finite_difference():
    z=np.linspace(0,1,9); masses=np.arange(1,10.); psi=lambda q:.2+q*q; a=lambda N:.4*N**.6; ap=lambda N:.24*N**-.4; cp=lambda N:.03
    r=decompose(z,masses,psi,a,ap,cp); j=6; eps=1e-6; N=masses.sum(); base=a(N)*np.dot(masses,psi(z))/N-.03*N
    mp=masses.copy(); mp[j]+=eps; pert=a(mp.sum())*np.dot(mp,psi(z))/mp.sum()-.03*mp.sum(); assert np.isclose((pert-base)/eps,r.total[j],rtol=2e-5)
def test_cutoff_and_centering():
    z=np.linspace(0,1,20); masses=np.ones(20); a=lambda N:N**.5; ap=lambda N:.5*N**-.5; r=decompose(z,masses,lambda q:q,a,ap,lambda N:0)
    c=cutoff((0,1),r.average_option,masses.sum(),lambda q:q,a,ap,lambda N:0); assert c is not None
    pol=information_polarization(z,masses,lambda q:q,a); assert abs(np.dot(masses,pol))<1e-10

