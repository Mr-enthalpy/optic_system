"""No hardware: independent Fourier and inverse-problem checks for the I1 candidate."""
import numpy as np
import pytest
from experiments.psf_structure_factor.model import (
    fine_basis, coefficients, parity_strengths, fit_positive_signal_signed_background,
)


def test_direct_periodic_cell_fourier():
    # Midpoint quadrature of two translated rectangles; compare complex phase, not just intensity.
    n = 512
    x = (np.arange(n)+.5)/n-.5
    width = np.array([64/n, 96/n])
    first = (abs(x[:, None]) < width[0]/2)*(abs(x[None, :]) < width[1]/2)
    second = np.roll(first, (n//2, n//2), axis=(0, 1))
    cell = first+.7*np.exp(.4j)*second
    orders = np.array([(m, k) for m in range(-4, 5) for k in range(-4, 5)])
    numerical = np.array([np.mean(cell*np.exp(-2j*np.pi*(m*x[:, None]+k*x[None, :])))
                          for m, k in orders])/np.prod(width)
    expected = coefficients(orders, width, .7, .4, 'rectangle')
    np.testing.assert_allclose(numerical, expected, atol=2e-4)


def test_extinction_and_gauges():
    ij = np.array([[0, 0], [1, 0], [-2, 1], [1, 1]])
    c = coefficients(ij, [.1, .12], 1., 0.)
    assert np.all(c[[1, 2]] == 0)
    anti = coefficients(ij, [.1, .12], 1., np.pi)
    np.testing.assert_allclose(anti[[0, 3]], 0, atol=1e-14)
    for rho, phase in [(.3, .7), (.8, 1.2)]:
        e, o = parity_strengths(rho, phase)
        np.testing.assert_allclose(parity_strengths(rho, -phase), [e, o])
        np.testing.assert_allclose(np.array(parity_strengths(1/rho, phase))*rho**2, [e, o])
    assert parity_strengths(0, 0) == (1., 1.)


def test_integer_mapping_and_translation():
    d = np.array([[4.762, -4.762], [6.519, 6.576]])
    hk = np.array([[2, -1], [-3, 4], [0, 0]])
    mn = np.c_[hk[:, 0]-hk[:, 1], hk[:, 0]+hk[:, 1]]
    q = fine_basis(d)
    np.testing.assert_allclose(hk@d.T, mn@q.T)
    assert np.all(mn.sum(1) % 2 == 0)
    np.testing.assert_allclose(d@np.array([.5, .5]), q@np.array([0., 1.]))


def test_prediction_recovery_with_signed_nuisance():
    rng = np.random.default_rng(7201)
    x = np.linspace(-1, 1, 500)
    a = np.c_[np.exp(-((x+.35)/.09)**2), np.exp(-((x-.4)/.12)**2)]
    b = np.c_[np.ones(len(x)), x]
    y = a@np.array([3., .3])+b@np.array([-.2, .15])+rng.normal(0, .001, len(x))
    train = np.arange(len(x)) % 2 == 0
    amp, nuisance, pred = fit_positive_signal_signed_background(a, b, y, np.ones(len(x)), train)
    np.testing.assert_allclose(amp, [3., .3], atol=.001)
    assert nuisance[0] < 0
    assert np.sqrt(np.mean((pred[~train]-y[~train])**2)) < .0015


def test_bad_basis_rejected():
    with pytest.raises(ValueError):
        fine_basis(np.ones((2, 2)))
