import numpy as np
from experiments.psf_structure_factor.coherent import fields,intensity
from experiments.psf_structure_factor.robustness import source_grid,angular_metric

def test_source_average_and_zero_limit():
 x,y=np.meshgrid(np.arange(-4,5,2.),np.arange(-4,5,2.));x=x.ravel();y=y.ravel()
 pos=np.array([[0.,0.],[2.,0.]]);ij=np.array([[0,0],[1,0]]);env=np.ones(2)
 a=source_grid(x,y,pos,ij,env,3.,.1,'circle')
 np.testing.assert_allclose(a[0],fields(x,y,pos,ij,env,3.,.1,pupil='circle'))
 direct=intensity(a[0],.8,.3)/3
 for dx,dy in ((2,0),(-2,0),(0,2),(0,-2)):
  direct+=intensity(fields(x+dx,y+dy,pos,ij,env,3.,.1,pupil='circle'),.8,.3)/6
 np.testing.assert_allclose(intensity(a[2],.8,.3),direct,atol=1e-12)

def test_angular_removes_ring_offsets():
 x,y=np.meshgrid(np.arange(-50,51,2.),np.arange(-50,51,2.));x=x.ravel();y=y.ravel();r=np.hypot(x,y)/550
 mask=(r>=.025)&(r<.09);v=np.sin(2*np.arctan2(y,x))
 shift=np.digitize(r,np.linspace(.025,.09,4))*20+7
 a=angular_metric(x,y,v,mask,550);b=angular_metric(x,y,v+shift,mask,550)
 assert a['cells']==24
 np.testing.assert_allclose(a['rms'],b['rms'],atol=1e-12)

def test_circle_pixel_quadrature():
 x=np.linspace(-5,5,31);y=x*.3;args=(x,y,np.array([[0.,0.]]),np.array([[0,0]]),np.ones(1),2.5,0.)
 np.testing.assert_allclose(fields(*args,pupil='circle'),fields(*args,pupil='circle',quadrature=8),atol=1e-7)
