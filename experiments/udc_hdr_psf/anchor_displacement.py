"""Offline displacement of two dark-subtracted native-pixel anchor images."""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize


def displacement(reference, moving, center_xy):
    """Return image motion (dx, dy), normalized correlation and grid peak margin."""
    if reference.ndim != 2 or reference.shape != moving.shape:
        raise ValueError("Provide two 2-D arrays of identical shape")
    cx, cy = center_xy
    if min(cx, cy, reference.shape[1]-1-cx, reference.shape[0]-1-cy) < 134:
        raise ValueError("The ring and filter/search margins must fit inside the images")
    ix, iy = round(cx), round(cy)
    y, x = np.mgrid[iy-110:iy+111:3, ix-110:ix+111:3]
    radius = np.hypot(x-cx, y-cy)
    selected = (radius >= 66) & (radius <= 110)
    y, x = y[selected], x[selected]
    ref = gaussian_filter(reference.astype(float), 3)[y, x]
    ref -= ref.mean()
    ref_norm = np.linalg.norm(ref)
    target = gaussian_filter(moving.astype(float), 3)
    if ref_norm == 0 or not np.isfinite(ref_norm):
        raise ValueError("Reference ring lacks finite contrast")

    def score(values):
        dx, dy = values
        obs = map_coordinates(target, (y+dy, x+dx), order=1)
        obs -= obs.mean()
        denom = ref_norm * np.linalg.norm(obs)
        if denom == 0 or not np.isfinite(denom):
            raise ValueError("Moving ring lacks finite contrast")
        return np.dot(obs, ref)/denom

    lattice = np.array([(dx, dy) for dx in range(-8, 9) for dy in range(-8, 9)])
    scores = np.array([score(v) for v in lattice])
    peak = lattice[scores.argmax()]
    local = minimize(lambda v: -score(v), peak.astype(float), method="Powell",
                     bounds=[(max(-8, n-1), min(8, n+1)) for n in peak],
                     options={"xtol": 0.001, "ftol": 1e-10})
    if not local.success:
        raise ValueError("Subpixel refinement failed")
    remote = np.linalg.norm(lattice-local.x, axis=1) >= 3
    return local.x, -local.fun, -local.fun-scores[remote].max()
