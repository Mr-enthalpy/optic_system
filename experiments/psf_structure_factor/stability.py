"""Equivalent real-field beta=0 evaluation; no additional optical parameters."""
import numpy as np
from numpy.polynomial.legendre import leggauss


def difference_moments(x, y, positions, indices, envelope, scale, source, quadrature=4):
    """Square pupil only. Accumulate (E-O)^2, (E-O)O, O^2 before cancellation."""
    odd = indices.sum(1) % 2 == 1
    nodes, weights = leggauss(quadrature)
    modes = [(0, 0, 1.)] if source == 0 else [
        (0, 0, 1/3), (source, 0, 1/6), (-source, 0, 1/6),
        (0, source, 1/6), (0, -source, 1/6)]
    result = np.zeros((len(x), 3))
    for sx, sy, sw in modes:
        for u, wu in zip(nodes/2, weights/2):
            for v, wv in zip(nodes/2, weights/2):
                k = np.sinc((x[:, None]+sx+u-positions[:, 0])/scale)
                k *= np.sinc((y[:, None]+sy+v-positions[:, 1])/scale)
                e = k[:, ~odd] @ envelope[~odd]
                o = k[:, odd] @ envelope[odd]
                d = e-o
                result += sw*wu*wv*np.column_stack((d*d, d*o, o*o))
    return result


def stable_intensity(m, modulus, phase):
    # b=1+z, evaluated without subtracting two nearly equal cosines.
    q = (phase % (2*np.pi))-np.pi
    br = (1-modulus)+2*modulus*np.sin(q/2)**2
    bi = -modulus*np.sin(q)
    return m[:, 0]+2*br*m[:, 1]+(br*br+bi*bi)*m[:, 2]
