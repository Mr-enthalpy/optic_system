import numpy as np
from experiments.psf_structure_factor.stability import stable_intensity, difference_moments
from experiments.psf_structure_factor.coherent import fields, intensity


def test_near_cancellation_direct_field():
    e=np.array([1., 1.+1e-8, .5]);o=np.array([1.,1.,.5-1e-9]);d=e-o
    m=np.column_stack((d*d,d*o,o*o))
    for r,p in [(1.,np.pi),(1.+1e-7,np.pi),(1.,np.pi-1e-6),(.3,.7)]:
        expected=abs(e+r*np.exp(1j*p)*o)**2
        np.testing.assert_allclose(stable_intensity(m,r,p),expected,rtol=1e-8,atol=1e-29)


def test_same_model_and_pixel_integral():
    x=np.array([-.5,2.,5.]);y=np.array([.2,3.,-2.]);ij=np.array([[0,0],[1,0],[0,1],[1,1]])
    pos=ij*4.;env=np.array([1.,.8,.7,.5])
    stable=difference_moments(x,y,pos,ij,env,12.,0)
    old=fields(x,y,pos,ij,env,12.,0)
    for r,p in [(1.,np.pi),(.8,2.),(2.,0.)]:
        np.testing.assert_allclose(stable_intensity(stable,r,p),intensity(old,r,p),rtol=1e-10,atol=1e-14)
