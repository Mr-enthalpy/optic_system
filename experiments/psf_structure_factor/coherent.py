"""I2 finite rectangular pupil; pixel-integrated intensity, explicit conditional units."""
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import j1


def fields(x, y, positions, indices, envelope, first_zero, beta, quadrature=4, pupil='square'):
    if first_zero <= 0 or quadrature < 2:
        raise ValueError('positive pupil scale and quadrature >=2 required')
    nodes, weights = leggauss(quadrature)
    odd = indices.sum(1) % 2 == 1
    phase = np.exp(-1j*beta*np.sum(indices**2, axis=1))
    c = envelope*phase
    # columns: incoherent even/odd, coherent even/odd, Re/Im of O conj(E)
    out = np.zeros((len(x), 6))
    for u, wu in zip(nodes/2, weights/2):
      for v, wv in zip(nodes/2, weights/2):
        dx=(x[:,None]+u-positions[:,0])/first_zero
        dy=(y[:,None]+v-positions[:,1])/first_zero
        if pupil == 'square':
            k = np.sinc(dx)*np.sinc(dy)
        elif pupil == 'circle':
            arg=3.8317059702075125*np.hypot(dx,dy)
            k=np.ones_like(arg);np.divide(2*j1(arg),arg,out=k,where=arg!=0)
        else:
            raise ValueError('unknown pupil')
        e = k[:,~odd]@c[~odd]; o = k[:,odd]@c[odd]
        cross = o*np.conj(e)
        out += wu*wv*np.column_stack((k[:,~odd]**2@(envelope[~odd]**2),
             k[:,odd]**2@(envelope[odd]**2), abs(e)**2,abs(o)**2,cross.real,cross.imag))
    return out


def intensity(moments, modulus, phase):
    z = modulus*np.exp(1j*phase)
    return moments[:,2]+modulus**2*moments[:,3]+2*(z.real*moments[:,4]-z.imag*moments[:,5])
