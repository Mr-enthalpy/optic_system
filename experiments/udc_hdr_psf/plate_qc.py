"""Offline QC of closed four-plan blocks on the optical plate holder."""
import time
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import minimize

DARK_GAP_MAX_MIN = 25.0

if __package__:
    from . import plate_actions
    from .anchor_displacement import displacement
else:
    import plate_actions
    from anchor_displacement import displacement


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evidence(stage, index):
    entry = stage.m['entries'][index]
    plan = Path(entry['plan']).stem
    target = stage.dest / plan
    row, = read(target / 'verified-plan-audit.json')
    link = read(target / 'gravity-link.json')
    if (link['run_id'] != row['id'] or link['payload_sha256'] != row['sha256']
            or link['plan'] != plan or row['exposure_us'] != 400000):
        raise ValueError(f'{plan}: inconsistent batch link')
    folder = stage.dest / 'gravity' / plan / str(link['attempt'])
    action = entry['module'].startswith('action_')
    intervention = None
    if action:
        intervention = plate_actions.verify(folder, entry, index % 4, read)
    if (action or entry['module'] == 'plate_cross') and entry['wavelength_nm'] is not None:
        tls = read(folder / 'tls.json')
        status = tls['final']
        if (status['grating'] != 1 or status['moving'] or not status['connected']
                or not abs(status['current_wavelength_nm']-entry['wavelength_nm']) <= .5):
            raise ValueError('Invalid monochromator readback')
        if tls['requested_nm'] != entry['wavelength_nm'] or tls['initial']['grating'] != 1:
            raise ValueError('Unexpected wavelength or grating')
    gravity = []
    for side in ('pre', 'post'):
        path = folder / (side + '.json')
        witness = read(path)
        if (digest(path) != link[side + '_sha256'] or witness['plan'] != plan
                or witness['side'] != side or int(witness['attempt']) != link['attempt']):
            raise ValueError(f'{plan}: invalid gravity association')
        gravity.append(witness['gravity_m_s2'] if witness['valid'] else None)
    ref, = (target / 'reference').glob('*/reference.json')
    doc = read(ref)
    expected = dict(plan_id=plan, session=stage.dest.name, nominal_nm=entry['wavelength_nm'],
                    scan_count=4, conditions='open', source='hardware', measurement_id=ref.parent.name,
                    plan_sha256=digest(stage.packet / entry['plan']))
    if any(doc.get(k) != v for k, v in expected.items()):
        raise ValueError(f'{plan}: wrong reference')
    for filename, key in [('spectrum.bin', 'raw_sha256'), ('spectrum.csv', 'csv_sha256')]:
        if digest(ref.parent / filename) != doc[key]:
            raise ValueError(f'{plan}: corrupt reference')
    extra = dict(intervention=intervention) if action else {}
    return dict(index=index, reference=doc['measurement_id'], gravity=gravity, **extra,
                midpoint_ms=(row['start_ms'] + row['end_ms']) / 2)


def bind(center):
    image = center.stack_mean(1) - center.stack_mean(0)
    peaks, _ = center.candidates(image)
    first, second = peaks[:2]
    x, y = first['x'], first['y']
    if (np.hypot(x-second['x'], y-second['y']) <= 40
            or second['block_value'] >= .5 * first['block_value']):
        raise ValueError('Ambiguous first anchor')
    for _ in range(2):
        x, y, _ = center.wing_centroid(image, x, y)
    if np.hypot(x-first['x'], y-first['y']) > 140:
        raise ValueError('Center escaped search area')
    return x, y


def load(center, index, origin):
    x, y = origin
    with center.batch(center.folders(index)[400000]) as (run, summary, archive):
        if len(run['frames']) != 6 or not summary['all_manual_readbacks_within_tolerance']:
            raise ValueError('Incomplete batch or bad readback')
        times = np.array([r['sensor_timestamp_ns'] for r in run['frames'][1:]], float)
        frames = [center.read_frame(archive, run, i) for i in range(1, 6)]
        crop = np.s_[y:y+300, x:x+300]
        raw = np.stack([frame[crop] for frame in frames])
        corrected = np.stack([center.chref.referenced(frame)[crop].copy() for frame in frames])
    if raw.shape != (5, 300, 300) or np.any(np.diff(times) <= 0):
        raise ValueError('Crop or frame time invalid')
    return raw, corrected, times


def flux_stats(cubes, bootstrap, indices, mask, weights):
    before, light, after = indices
    a, b, c = [cubes[i][:, mask].sum(1, dtype=float) for i in indices]
    w = weights[bootstrap[light]]
    values = b - (1-weights)*a.mean() - weights*c.mean()
    draws = (b[bootstrap[light]] - (1-w)*a[bootstrap[before]].mean(1)[:, None]
             - w*c[bootstrap[after]].mean(1)[:, None]).mean(1)
    return values.mean(), draws, abs(c.mean()-a.mean()) / 2


def flux_limit(left, right):
    a, u, d = left
    b, v, e = right
    if min(a, b) <= 0 or np.any(u+v <= 0):
        raise ValueError('Unsupported flux comparison')
    return float(abs(2*(b-a)/(a+b)) + 3*np.std(2*(v-u)/(v+u), ddof=1)
                 + 4*(b*d+a*e)/(a+b)**2)


def texture(image, x, y, offset):
    z = image.copy()
    for a, b in np.ndindex(2, 2):
        plane = z[a::2, b::2]
        bg = gaussian_filter(plane, 4)
        plane[:] = (plane-bg)/np.maximum(bg, 3)
    radius = np.hypot(x-offset[0], y-offset[1])
    return z*np.clip((radius-66)/8, 0, 1)*np.clip((145-radius)/8, 0, 1)


def carriers(image, x, y):
    z = texture(image, x, y, (0, 0))

    def objective(f):
        return -abs((z*np.exp(-2j*np.pi*(f[0]*x+f[1]*y))).sum())

    fits = [minimize(objective, seed, method='Nelder-Mead', options={'xatol': 1e-8})
            for seed in ([.209, -.001], [0, .1582])]
    if any(not fit.success for fit in fits):
        return None
    frequencies = np.array([fit.x for fit in fits])
    if np.linalg.cond(frequencies) > 3:
        return None
    return frequencies


def compare(a, b, xy, x, y, frequencies):
    offsets, phase = [], []
    valid = True
    for left, right in [(a, b), (a[:2], b[2:]), (a[2:], b[:2])]:
        u, v = left.mean(0), right.mean(0)
        move, corr, margin = displacement(u, v, xy)
        offsets.append(move.tolist())
        if len(offsets) == 1:
            reverse, _, _ = displacement(v, u, xy)
            closure = float(np.linalg.norm(reverse+move))
            valid = corr >= .99 and margin >= .04 and max(abs(move)) < 7 and closure <= .25
            quality = dict(correlation=float(corr), margin=float(margin), closure=closure)
        if frequencies is not None:
            waves = np.exp(-2j*np.pi*(frequencies[:, 0, None, None]*x
                                     + frequencies[:, 1, None, None]*y))
            ca = (waves*texture(u, x, y, (0, 0))).sum((1, 2))
            cb = (waves*texture(v, x, y, move)).sum((1, 2))
            delta = np.angle(ca*cb.conj())/(2*np.pi)
            branch = np.rint(frequencies@move-delta)
            error = float(max(abs(frequencies@move-delta-branch)))
            resolved = error < .25 and np.all(abs(ca*cb) > 0)
            phase.append(dict(branch=branch.tolist(), mismatch_cycles=error,
                              xy=np.linalg.solve(frequencies, delta+branch).tolist() if resolved else None))
    lengths = np.linalg.norm(offsets, axis=1)
    return dict(offsets=offsets, phase=phase, quality=quality, valid=bool(valid),
                stable=bool(valid and max(lengths) <= .90), moved=bool(valid and min(lengths) > 1.10))


def evaluate(stage, center, count, xy):
    if count % 4 or not 4 <= count <= len(stage.m['entries']):
        raise ValueError('Expected complete four-plan blocks')
    records = [evidence(stage, i) for i in range(count)]
    if len({r['reference'] for r in records}) != count:
        raise ValueError('Repeated reference UUID')
    origin = tuple(round(c)-150 for c in xy)
    local = np.subtract(xy, origin)
    y, x = np.indices((300, 300)) - local[::-1, None, None]
    radius = np.hypot(x, y)
    ring = (radius >= 66) & (radius <= 110)
    core = radius <= 12
    parity = ((np.arange(300)[:, None]+origin[1])%2)*2 + (np.arange(300)+origin[0])%2
    rng = np.random.default_rng(20261204)
    bootstrap = [rng.integers(0, 5, (2000, 5)) for _ in records]
    observations, history, pairs, blocks = {}, {}, [], []
    actions = stage.m['entries'][0]['module'].startswith('action_')
    continue_allowed = True
    passed = True
    frequencies = None
    for lo in range(0, count, 4):
        hi = lo+3
        raw, cubes, times = {}, {}, {}
        for i in range(lo, hi+1):
            raw[i], cubes[i], times[i] = load(center, i, origin)
            if i > lo and times[i][0] <= times[i-1][-1]:
                raise ValueError('Sensor clock discontinuity')
        dark = [float((raw[i][:, core].astype(float)-64).sum(1).mean()) for i in (lo, hi)]
        gap = (records[hi]['midpoint_ms']-records[lo]['midpoint_ms'])/60000
        blocks.append(dict(first=lo, dark_dn=dark, gap_min=gap))
        block_ok = 0 < gap <= DARK_GAP_MAX_MIN and max(map(abs, dark)) < 50
        if actions:
            elapsed = (times[lo+2].mean()-times[lo+1].mean())/1e9
            timing_ok = abs(elapsed-plate_actions.TARGET_SECONDS) <= plate_actions.TOLERANCE
            event = records[lo+2]['intervention']
            timing_ok &= 179 <= event['start_s'] <= 270 and event['start_s'] <= event['end_s'] <= 360
            blocks[-1].update(action=stage.m['entries'][lo]['module'], interval_s=float(elapsed),
                              timing_ok=bool(timing_ok))
            block_ok = block_ok and bool(timing_ok)
        continue_allowed &= block_ok
        passed &= block_ok
        for i in (lo+1, lo+2):
            wave = stage.m['entries'][i]['wavelength_nm']
            w = (times[i]-times[lo].mean())/(times[hi].mean()-times[lo].mean())
            image = cubes[i] - (1-w[:, None, None])*cubes[lo].mean(0) - w[:, None, None]*cubes[hi].mean(0)
            values = [flux_stats(cubes, bootstrap, (lo, i, hi), mask, w)
                      for mask in [ring]+[ring & (parity == k) for k in range(4)]]
            snr = [float(mean/max(np.hypot(draw.std(ddof=1), drift), 1e-12))
                   for mean, draw, drift in values[1:]]
            clipped = int((raw[i][:, ring] >= 1023).any(0).sum())
            support = float((ring.sum()-clipped)/(np.pi*(110**2-66**2)))
            usable = support >= .8 and clipped == 0 and min(snr) >= 20
            records[i].update(nm=wave, phase_snr=snr, phase_dn=[float(v[0]) for v in values[1:]],
                              support=support, clipped=clipped, usable=usable, flux=float(values[0][0]))
            if wave == 550:
                continue_allowed &= usable
                passed &= usable
                if i == 1:
                    frequencies = carriers(image.mean(0), x, y)
            previous = history.setdefault(wave, [])
            for j in dict.fromkeys(previous[:1]+previous[-1:]):
                if not usable or not records[j]['usable']:
                    continue
                old, old_stats = observations[j]
                result = compare(old, image, local, x, y, frequencies if wave == 550 else None)
                limit = flux_limit(old_stats, values[0])
                if actions:
                    within = j == lo+1 and i == lo+2
                    result['within_block'] = within
                    result['signed_flux'] = float(2*(values[0][0]-old_stats[0])/(values[0][0]+old_stats[0]))
                    if within:
                        result['same_frame_xy'] = [displacement(u, v, local)[0].tolist()
                                                   for u, v in zip(old, image)]
                    continue_allowed &= result['valid'] and limit <= .05
                pairs.append(dict(a=j, b=i, nm=wave, flux_limit=limit, **result))
                if wave == 550:
                    passed &= result['stable'] and limit <= .05
            if len(previous) > 1:
                del observations[previous[-1]]
            observations[i] = (image, values[0])
            previous.append(i)
    anchor = [r for r in records if r.get('nm') == 550]
    baseline_path = stage.dest / 'gravity-baseline.json'
    limits = np.asarray(read(baseline_path)['threshold_mg']) if baseline_path.exists() else None
    baseline = None
    for row in anchor:
        if None in row['gravity']:
            continue
        g = np.mean(row['gravity'], axis=0)
        if baseline is None:
            if row['index'] != 1:
                break
            baseline = g
        row['delta_mg'] = ((g-baseline)*1000/9.80665).tolist()
        if limits is not None:
            row['axis_exceeds'] = (np.abs(row['delta_mg']) > limits).tolist()
        row['angle_deg'] = float(np.degrees(np.arctan2(np.linalg.norm(np.cross(g, baseline)), g@baseline)))
    extra = {}
    if actions:
        extra['continue_allowed'] = bool(continue_allowed)
    return dict(session=stage.dest.name, count=count, center=list(xy), passed=bool(passed), **extra,
                dark_gap_limit_min=DARK_GAP_MAX_MIN,
                frequencies=frequencies.tolist() if frequencies is not None else None,
                records=records, blocks=blocks, pairs=pairs)


def baseline(destination, read_cache, store):
    if __package__:
        from .read_tilt import samples
    else:
        from read_tilt import samples
    records = []
    for index in range(7):
        if index:
            time.sleep(10)
        cache = read_cache()
        tail = samples(cache['lines'])[-20:]
        if len(tail) != 20 or not 0 <= cache['uptime']-tail[-1]['ts'] <= 2:
            raise ValueError('Stale baseline')
        cache['mean'] = np.mean([r['g'] for r in tail], axis=0).tolist()
        records.append(cache)
    means = np.asarray([row['mean'] for row in records])
    noise = np.std(means, axis=0, ddof=1)
    steps = [d for axis in means.T for d in np.diff(np.unique(axis.round(6)))]
    step = min(steps, default=.0005)
    limits = np.maximum(2*step, 3*noise)*1000/9.80665
    store(destination / 'gravity-baseline.json', dict(rows=records, threshold_mg=limits.tolist(),
          step_m_s2=float(step), axis_stdev_mg=(noise*1000/9.80665).tolist()))
