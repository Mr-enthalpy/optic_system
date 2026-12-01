"""Discrete incoherent source modes and offset-free angular diagnostic."""
import numpy as np
try:
    from .coherent import fields
except ImportError:
    from coherent import fields

def source_grid(x,y,pos,ij,env,scale,beta,pupil):
    gx=np.arange(x.min()-4,x.max()+5,2);gy=np.arange(y.min()-4,y.max()+5,2)
    xx,yy=np.meshgrid(gx,gy)
    m=fields(xx.ravel(),yy.ravel(),pos,ij,env,scale,beta,pupil=pupil).reshape(len(gy),len(gx),6)
    ix=np.rint((x-gx[0])/2).astype(int);iy=np.rint((y-gy[0])/2).astype(int)
    np.testing.assert_allclose(gx[ix],x,atol=1e-9);np.testing.assert_allclose(gy[iy],y,atol=1e-9)
    return {s:m[iy,ix] if s==0 else m[iy,ix]/3+(m[iy+s//2,ix]+m[iy-s//2,ix]+m[iy,ix+s//2]+m[iy,ix-s//2])/6 for s in (0,2,4)}

def angular_metric(x,y,residual,score,wave):
    r=np.hypot(x,y)/wave;theta=(np.arctan2(y,x)+2*np.pi)%(2*np.pi)
    edges=np.linspace(.025,.09,4);values=[];counts=[]
    for lo,hi in zip(edges[:-1],edges[1:]):
        ring=score&(r>=lo)&(r<hi)
        if not ring.any():continue
        mean=residual[ring].mean()
        for j in range(8):
            use=ring&(theta>=j*np.pi/4)&(theta<(j+1)*np.pi/4)
            if use.sum()<5:continue
            values.append(float(residual[use].mean()-mean));counts.append(int(use.sum()))
    return dict(rms=float(np.sqrt(np.average(np.array(values)**2,weights=counts))) if counts else None,
                cells=len(counts),pixels=sum(counts),values=values,counts=counts)
