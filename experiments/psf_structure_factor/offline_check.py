"""Explicit offline I1 diagnostic using the existing private native-crop bundle.

No device API, no default input, no overwrite. Helper snapshots are private evidence.
"""
from pathlib import Path
import argparse
import os
for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[key] = '1'
import sys
import hashlib
import json
import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import fine_basis, motif_amplitude, fit_positive_signal_signed_background


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    base = args.input.resolve(); out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(base))
    from analyse_series import Inputs, read, guard, sha
    from supported_halo import core_matrix
    inputs = Inputs(base)
    qc = read(base/'series_analysis_02/qc.json')
    latt = read(base/'lattice_exploration_01/lattice_candidates.json')
    source_paths = [Path(__file__), Path(__file__).with_name('model.py'),
                    base/'analyse_series.py', base/'supported_halo.py',
                    base/'series_analysis_02/qc.json', base/'lattice_exploration_01/lattice_candidates.json']
    results = []; geometry = []
    for pose in 'BC':
      for wave in (450, 500, 550, 600, 650):
        key = f'{pose}_{wave}_p01'; info = qc[f'{pose}_{wave}']
        center = np.array(info['center_xy']); label = info['source_label']; roi = pose+'_primary'
        rect = inputs.rect(roi)
        yy, xx = np.mgrid[0:rect[3]:2, 1:rect[2]:2]
        x = xx+rect[0]-center[0]; y = yy+rect[1]-center[1]
        radius = np.hypot(x, y)/wave
        raw = {t: inputs.stack(label, t, roi) for t in (25600, 102400)}
        safe = (radius >= .025) & (radius < .09)
        for value in raw.values():
            safe &= ((~guard(value)) & (value.max(0) < 1000))[::2, 1::2]
        x = x[safe]; y = y[safe]
        q = fine_basis(latt[pose]['D_columns_px_per_nm'])*wave
        origin = np.array(latt[pose]['groups'][f'{wave}_p01']['origin_u'])*wave
        indices = np.array([(m, n) for m in range(-40, 41) for n in range(-40, 41)])
        positions = indices@q.T+origin
        use = np.linalg.norm(positions, axis=1) < .14*wave
        indices = indices[use]; positions = positions[use]
        old = base/f'grid_joint_02/{key}.json'; source_paths.append(old)
        sigma = read(old)['sigma_px']
        core = core_matrix(x, y, positions, sigma)
        odd = indices.sum(1) % 2 == 1
        background = np.c_[np.ones(len(x)), x/(.09*wave), y/(.09*wave)]
        checker = (np.floor((x+1000)/8).astype(int)+np.floor((y+1000)/8).astype(int)) % 2
        geometry.append(dict(key=key, q_px=q.tolist(), origin_px=origin.tolist(), sigma_px=sigma,
                             safe_pixels=len(x), candidate_sources=len(indices)))
        arrays = {'x': x, 'y': y, 'indices': indices, 'positions': positions}
        for t in (25600, 102400):
          v = raw[t][:, ::2, 1::2][:, safe]
          darks = [d[:, ::2, 1::2][:, safe] for d in inputs.dark(t, roi, label)]
          signal = v-np.mean([d.mean(0) for d in darks], axis=0)
          train_y = signal[::2].mean(0); test_y = signal[1::2].mean(0)
          variance = v[::2].var(0, ddof=1)/3+sum(d.var(0, ddof=1)/(len(d)*len(darks)**2) for d in darks)+.25
          weight = 1/np.sqrt(variance)
          arrays[f'{t}_train'] = train_y; arrays[f'{t}_test'] = test_y
          for fold in (0, 1):
            train = checker == fold; score = ~train
            assert train.sum() > 30 and score.sum() > 30
            for family in ('gaussian', 'rectangle'):
              bounds = [(0.01, .20)]*2 if family == 'gaussian' else [(.02, .45)]*2
              starts = [[.03,.03],[.10,.10],[.18,.06],[.06,.18]] if family == 'gaussian' else [[.05,.05],[.20,.20],[.40,.10],[.10,.40]]
              for mode in ('E', 'U', 'P'):
                def evaluate(width):
                    env = motif_amplitude(indices, width, family)**2
                    pair = np.column_stack([core@(env*(~odd)), core@(env*odd)])
                    a = pair[:, :1] if mode == 'E' else pair.sum(1)[:, None] if mode == 'U' else pair
                    amp, nuisance, pred = fit_positive_signal_signed_background(a, background, train_y, weight, train)
                    loss = np.mean(((train_y-pred)[train]*weight[train])**2)
                    return loss, amp, nuisance, pred, pair
                runs = [minimize(lambda width: evaluate(width)[0], start, method='L-BFGS-B', bounds=bounds,
                                 options={'maxiter': 120, 'ftol': 1e-10}) for start in starts]
                valid = [r for r in runs if r.success and np.isfinite(r.fun)]
                if not valid:
                    raise RuntimeError(f'No converged training solution: {key} {t} {fold} {family} {mode}')
                best = min(valid, key=lambda r: r.fun)
                loss, amp, nuisance, pred, pair = evaluate(best.x)
                rvalue = float(amp[1]/amp[0]) if mode == 'P' and amp[0] > 1e-12 else None
                row = dict(key=key, exposure_us=t, fold=fold, family=family, mode=mode,
                    widths=best.x.tolist(), converged=bool(best.success), message=str(best.message),
                    starts_converged=sum(bool(r.success) for r in runs), training_mse=float(loss),
                    converged_selection_loss_increase=float(best.fun-min(r.fun for r in runs)),
                    held_mse=float(np.mean(((test_y-pred)[score]*weight[score])**2)),
                    held_pixels=int(score.sum()), amplitudes_dn=amp.tolist(), background_dn=nuisance.tolist(),
                    conditional_odd_even_ratio=rvalue,
                    at_width_boundary=bool(any(min(abs(w-lo),abs(w-hi)) < 1e-5 for w,(lo,hi) in zip(best.x,bounds))),
                    template_cosine=float(np.dot(pair[train,0]*weight[train],pair[train,1]*weight[train])/
                         (np.linalg.norm(pair[train,0]*weight[train])*np.linalg.norm(pair[train,1]*weight[train]))))
                if mode == 'P':
                    row['sectors'] = []
                    for sx, sy in ((-1,-1),(-1,1),(1,-1),(1,1)):
                        region = (x*sx >= 0)&(y*sy >= 0); tr = train&region; te = score&region
                        if min(tr.sum(),te.sum()) < 30:
                            row['sectors'].append({'sign_xy':[sx,sy], 'status':'insufficient_support'}); continue
                        aa,bb,pp = fit_positive_signal_signed_background(pair,background,train_y,weight,tr)
                        row['sectors'].append(dict(sign_xy=[sx,sy],status='complete',
                            conditional_ratio=float(aa[1]/aa[0]) if aa[0]>1e-12 else None,
                            held_mse=float(np.mean(((test_y-pp)[te]*weight[te])**2)),
                            shared_held_mse=float(np.mean(((test_y-pred)[te]*weight[te])**2))))
                results.append(row)
                arrays[f'{t}_{fold}_{family}_{mode}_prediction'] = pred
            write(out/'results.json', results)
            print(key,t,fold,'complete',flush=True)
        np.savez_compressed(out/f'{key}.npz', **arrays)
    write(out/'geometry.json',geometry)
    snapshots=out/'snapshots'; snapshots.mkdir()
    hashes={}
    for p in source_paths:
        hashes[str(p.relative_to(base)) if p.is_relative_to(base) else p.name]=sha(p)
        if p.suffix=='.py': (snapshots/p.name).write_bytes(p.read_bytes())
    write(out/'provenance.json',dict(inputs=inputs.hashes, source_hashes=hashes,
        protocol='e5d0593', limitation='conditional incoherent-order diagnostic, no phase/energy admission',
        models=len(results), all_selected_converged=all(r['converged'] for r in results)))
    print('completed',len(results),'models',flush=True)


if __name__ == '__main__':
    main()
