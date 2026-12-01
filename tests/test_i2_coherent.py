import numpy as np
from experiments.psf_structure_factor.coherent import fields,intensity


def test_single_order_and_quadrature():
    x=np.linspace(-4,4,31);y=x*.2
    args=(x,y,np.array([[0.,0.]]),np.array([[0,0]]),np.array([1.]),1.5,.3)
    a=fields(*args,quadrature=4);b=fields(*args,quadrature=8)
    np.testing.assert_allclose(a,b,atol=2e-6)
    np.testing.assert_allclose(intensity(a,2,.7),a[:,0])


def test_cross_term_changes_sign():
    x=np.linspace(-2,2,30);y=np.zeros(30)
    a=fields(x,y,np.array([[-.4,0],[.4,0]]),np.array([[0,0],[1,0]]),np.ones(2),2.,0.)
    plus=intensity(a,1,0);minus=intensity(a,1,np.pi)
    np.testing.assert_allclose((plus+minus)/2,a[:,0]+a[:,1],atol=1e-14)
    assert np.max(plus-minus)>1
    assert min(plus.min(),minus.min())>=-1e-14
