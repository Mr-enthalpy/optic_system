"""Opt-in I1 candidate, not an admitted PSF or an OLED layout reconstruction."""
from __future__ import annotations
import numpy as np
from scipy.optimize import nnls


def fine_basis(strong_basis):
    d = np.asarray(strong_basis, dtype=float)
    if d.shape != (2, 2) or not np.isfinite(d).all() or abs(np.linalg.det(d)) < 1e-12:
        raise ValueError('strong basis must be a finite nonsingular 2x2 matrix')
    return np.column_stack(((d[:, 0]-d[:, 1])/2, (d[:, 0]+d[:, 1])/2))


def motif_amplitude(indices, widths, family='gaussian'):
    ij = np.asarray(indices, dtype=float)
    w = np.asarray(widths, dtype=float)
    if ij.ndim != 2 or ij.shape[1] != 2 or w.shape != (2,):
        raise ValueError('expected N x 2 indices and two widths')
    if not np.isfinite(ij).all() or not np.isfinite(w).all() or np.any(w <= 0):
        raise ValueError('finite indices and positive widths required')
    if family == 'gaussian':
        return np.exp(-2*np.pi**2*np.sum((ij*w)**2, axis=1))
    if family == 'rectangle':
        return np.prod(np.sinc(ij*w), axis=1)
    raise ValueError(f'unknown motif {family}')


def coefficients(indices, widths, rho, phase, family='gaussian'):
    ij = np.asarray(indices)
    if not np.equal(ij, np.round(ij)).all():
        raise ValueError('integer order labels required')
    if not np.isfinite(rho) or rho < 0 or not np.isfinite(phase):
        raise ValueError('finite nonnegative rho and finite phase required')
    parity = 1-2*(np.sum(ij, axis=1).astype(int) % 2)
    return motif_amplitude(ij, widths, family)*(1+parity*rho*np.exp(1j*phase))


def parity_strengths(rho, phase):
    """Return strengths, not a ratio: the even class can vanish."""
    b = rho*np.exp(1j*phase)
    return float(abs(1+b)**2), float(abs(1-b)**2)


def fit_positive_signal_signed_background(signal, background, y, weight, train):
    """Exact variable projection for few nonnegative signal and signed nuisance columns."""
    a = np.asarray(signal); b = np.asarray(background)
    aw = a[train]*weight[train, None]; bw = b[train]*weight[train, None]
    yw = y[train]*weight[train]
    # Projection by least squares handles any rank deficiency in the nuisance plane.
    pa = aw-bw@np.linalg.lstsq(bw, aw, rcond=None)[0]
    py = yw-bw@np.linalg.lstsq(bw, yw, rcond=None)[0]
    norm = np.linalg.norm(pa, axis=0)
    if np.any(norm < 1e-12):
        raise ValueError('signal column has no independent training support')
    amp = nnls(pa/norm, py)[0]/norm
    nuisance = np.linalg.lstsq(bw, yw-aw@amp, rcond=None)[0]
    prediction = a@amp+b@nuisance
    return amp, nuisance, prediction
