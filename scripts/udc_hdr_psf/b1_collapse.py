"""Evaluate the registered B1 halo collapse from native decoded repeats."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def batches(target):
    groups = {}
    for batch in sorted(target.glob("batch_*")):
        for path in sorted(batch.glob("export/device_files/captures/*/frame_*_result.json")):
            values = read(path)["values"]
            ns = values["android.sensor.exposureTime"]
            if values.get("android.statistics.hotPixelMap"):
                raise ValueError("Explicit bad-pixel list requires coordinate verification")
            frame = batch / "decoded" / path.name.replace("_result.json", ".npy")
            groups.setdefault(ns, []).append(frame)
    return groups


def patch(paths, rect):
    x, y, width, height = rect
    return np.stack([np.load(str(f), mmap_mode="r")[y:y+height, x:x+width] for f in paths])


def overlap(source, target, step):
    left = np.maximum(target[:, None]-step/2, source[None, :]-1)
    right = np.minimum(target[:, None]+step/2, source[None, :]+1)
    return np.maximum(0, right-left)/step


def counts(rng, n, draws):
    return rng.multinomial(n, np.ones(n)/n, size=draws)/float(n)


def run(session, output):
    progress = read(session/"progress.json")
    records = progress["accepted_bands"]
    waves = [b["wavelength_nm"] for b in records]
    assert waves == [450, 500, 550, 600, 650]
    output.mkdir(parents=True, exist_ok=False)
    dark = [batches(session/"captures"/name) for name in ("dark_start","dark_end")]
    pitch = 2/450.0
    axis = np.arange(-23,24)*pitch
    radius = np.hypot(axis[:,None],axis)
    annulus = (radius >= .035) & (radius < .10)
    rng = np.random.RandomState(550)
    draws = 10000
    # Stratify the common dark draws by opening/closing set across all bands.
    dark_weights = np.column_stack([counts(rng,3,draws) for _ in dark])/2
    stored = {}
    report = {}
    for plane, py, px in [("B",0,0),("Gr",0,1),("Gb",1,0),("R",1,1)]:
        bands = []
        common = annulus.copy()
        coverage = []
        for b in records:
            wave = b["wavelength_nm"]
            g = batches(session/b["target"])
            exact = set(g).intersection(dark[0],dark[1])
            assert exact == {400000000}
            rect = b["window_xywh"]
            ox, oy, width, height = rect
            assert ox%2 == oy%2 == 0
            lights = patch(g[400000000],rect)
            darks = patch(dark[0][400000000]+dark[1][400000000],rect)
            assert len(lights)==3 and len(darks)==6
            clipped = lights.max(0) >= progress["session_ceiling_dn"]-1
            guard = np.zeros_like(clipped)
            for dy,dx in itertools.product(range(-3,4),repeat=2):
                if dy*dy+dx*dx<=9:
                    guard |= np.roll(np.roll(clipped,dy,0),dx,1)
            valid = ~guard & (lights.mean(0)-darks.mean(0)>5*darks.std(0,ddof=1))
            frames = np.concatenate((lights,darks))[:,py::2,px::2]
            short = patch(g[min(g)][:3],rect)
            def center(weights):
                iy,ix = np.unravel_index(np.argmax(np.tensordot(weights,short,axes=1)),short.shape[1:])
                return int(ix+ox),int(iy+oy)
            point = center([1,1,1])
            assert list(point)==b["peak_xy"]
            center_cases = list(itertools.combinations_with_replacement(range(3),3))
            centers = [center(np.bincount(case,minlength=3)) for case in center_cases]
            prob = [1 if len(set(c))==1 else 6 if len(set(c))==3 else 3 for c in center_cases]
            unique = sorted(set(centers))
            center_prob = [sum(p for c,p in zip(centers,prob) if c==v)/27 for v in unique]
            maps = {}
            support = annulus.copy()
            for cx,cy in unique:
                ax = overlap(np.arange(px,width,2)+ox-cx,axis*wave,pitch*wave)
                ay = overlap(np.arange(py,height,2)+oy-cy,axis*wave,pitch*wave)
                support &= ay.dot(valid[py::2,px::2]).dot(ax.T)>1-1e-8
                # Density per unit u area, DN per second, unit native pixel area.
                maps[cx,cy] = np.stack([ay.dot(f).dot(ax.T) for f in frames])*wave**2/.4
            common &= support
            coverage.append(int(support.sum()))
            bands.append((maps,point,unique,center_prob))
        n=int(common.sum())
        stored[plane+"_mask"]=common
        report[plane]={"annulus_cells":int(annulus.sum()),"band_cells":coverage,"common_cells":n}
        if n<2:
            continue
        observed=[]; halves=[[],[]]; flux=[]; sims=[]
        for maps,point,unique,prob in bands:
            fields=maps[point][:,common]
            raw=fields[:3].mean(0)-fields[3:].mean(0)
            total=raw.sum()*pitch**2
            assert total>0
            flux.append(float(total))
            shape=raw/total
            observed.append(shape)
            for i in range(2):
                h=fields[i:3:2].mean(0)-fields[3+i::2].mean(0)
                halves[i].append(h/(h.sum()*pitch**2))
            indices=rng.choice(len(unique),size=draws,p=prob)
            light_weights=counts(rng,3,draws)
            noise=np.empty((draws,n))
            for index,key in enumerate(unique):
                select=indices==index
                f=maps[key][:,common]
                sample=light_weights[select].dot(f[:3])-dark_weights[select].dot(f[3:])
                integrals=sample.sum(1)*pitch**2
                assert np.all(integrals>0)
                noise[select]=sample/integrals[:,None]-shape
            sims.append(noise)
        obs=np.array(observed)
        residual=obs-obs.mean(0)
        def spectrum(rows):
            a=np.array(rows)
            return np.linalg.svd((a-a.mean(0))*pitch,compute_uv=False)[:4]
        singular=spectrum(obs)
        maxima=[]
        errors=np.zeros_like(residual)
        for start in range(0,draws,100):
            noise=np.stack([v[start:start+100] for v in sims],axis=1)
            noise-=noise.mean(1,keepdims=True)
            errors+=(noise**2).sum(0)
            gram=np.matmul(noise,noise.transpose(0,2,1))*pitch**2
            maxima.extend(np.sqrt(np.maximum(0,np.linalg.eigvalsh(gram)[:,-1])))
        threshold=float(np.percentile(maxima,99.75))
        stored[plane+"_residual"]=residual
        stored[plane+"_residual_rms_noise"]=np.sqrt(errors/draws)
        report[plane].update(singular=singular.tolist(),threshold=threshold,
            count=int((singular>threshold).sum()),split=[spectrum(h).tolist() for h in halves],
            T_obs=flux,T_relative=(np.array(flux)/flux[2]).tolist())
    np.savez_compressed(str(output/"residual.npz"),axis_px_per_nm=axis,wavelength_nm=waves,
                        cell_area=pitch**2,**stored)
    (output/"result.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("session",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    run(args.session,args.output)
