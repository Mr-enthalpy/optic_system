"""Frozen geometry/envelope/cutoff pressure checks; explicit private inputs, no hardware."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import argparse,json,sys,hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from model import motif_amplitude,fit_positive_signal_signed_background as fit
from coherent import intensity
from robustness import source_grid,angular_metric
from nuisance import scenarios

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    base=args.input.resolve();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    sys.path.insert(0,str(base));from analyse_series import Inputs,read,guard
    inputs=Inputs(base);qc=read(base/'series_analysis_02/qc.json');old=read(base/'i1_two_motif_02/results.json');prior=read(base/'i2_robustness_01/results.json');rows=[]
    for previous in prior:
        key=previous['key'];fold=previous['fold'];pose=key[0];wave=int(key[2:5]);t=102400
        z=np.load(base/f'i1_two_motif_02/{key}.npz');x=z['x'];y=z['y'];info=qc[f'{pose}_{wave}'];roi=pose+'_primary';rect=inputs.rect(roi)
        yy,xx=np.mgrid[0:rect[3]:2,1:rect[2]:2];xx=xx+rect[0]-info['center_xy'][0];yy=yy+rect[1]-info['center_xy'][1];r=np.hypot(xx,yy)/wave
        raw={t:inputs.stack(info['source_label'],t,roi) for t in (25600,102400)};safe=(r>=.025)&(r<.09)
        for v in raw.values():safe&=((~guard(v))&(v.max(0)<1000))[::2,1::2]
        np.testing.assert_allclose(xx[safe],x);np.testing.assert_allclose(yy[safe],y)
        v=raw[t][:,::2,1::2][:,safe];ds=[d[:,::2,1::2][:,safe] for d in inputs.dark(t,roi,info['source_label'])]
        w=1/np.sqrt(v[::2].var(0,ddof=1)/3+sum(d.var(0,ddof=1)/(len(d)*len(ds)**2) for d in ds)+.25)
        train_y=z[f'{t}_train'];test_y=z[f'{t}_test'];short=z['25600_test'];bg=np.c_[np.ones(len(x)),x/(.09*wave),y/(.09*wave)]
        train=(np.floor((x+1000)/8).astype(int)+np.floor((y+1000)/8).astype(int))%2==fold;score=~train
        seeds={f:next(a for a in old if a['key']==key and a['fold']==fold and a['exposure_us']==t and a['mode']=='P' and a['family']==f) for f in ('gaussian','rectangle')}
        variants=scenarios(z['indices'],z['positions'],wave,seeds['gaussian']['widths'],seeds['rectangle']['widths'])
        configs=list(dict.fromkeys((previous['selected'][mode]['pupil'],previous['selected'][mode]['scale'],previous['selected'][mode]['source']) for mode in ('D','C')))
        frozen=previous['selected']['C'];frozen_config=(frozen['pupil'],frozen['scale'],frozen['source']);reference=None;cut_predictions={}
        def solve(A):
            amp,b,pred=fit(A,bg,train_y,w,train)
            return float(np.mean(((train_y-pred)[train]*w[train])**2)),amp,b,pred
        for name,variant in variants.items():
            candidates=[];fixed_prediction=None
            for pupil,scale,source in configs:
                m=source_grid(x,y,variant['positions'],variant['indices'],motif_amplitude(variant['indices'],variant['widths'],variant['family']),scale,0.,pupil)[source]
                if (pupil,scale,source)==frozen_config:
                    fixed_prediction=intensity(m,*frozen['parameters'])*frozen['amp'][0]+bg@frozen['background']
                for mode in ('D','G','C'):
                    parameters=None
                    if mode=='C':
                        def obj(v):return solve(intensity(m,np.exp(v[0]),v[1])[:,None])[0]
                        runs=[minimize(obj,[0,ph],bounds=[(-4.605170186,2.302585093),(-np.pi,np.pi)],method='L-BFGS-B') for ph in (-2.,0.,2.)]
                        valid=[v for v in runs if v.success and np.isfinite(v.fun)]
                        if not valid:raise RuntimeError(f'no converged candidate {key} {fold} {name}')
                        best=min(valid,key=lambda v:v.fun);parameters=[float(np.exp(best.x[0])),float(best.x[1])];A=intensity(m,*parameters)[:,None]
                    else:A=m[:,:2] if mode=='D' else m[:,2:4]
                    loss,amp,b,pred=solve(A);res=test_y-pred
                    row=dict(mode=mode,pupil=pupil,scale=scale,source=source,parameters=parameters,training_mse=loss,
                        held_mse=float(np.mean((res[score]*w[score])**2)),angular=angular_metric(x,y,res,score,wave),
                        short_mse=float(np.mean((short[score]-pred[score]/4)**2)),amplitudes=amp.tolist())
                    if name=='baseline':
                        before=next(a for a in previous['candidates'] if a['mode']==mode and (a['pupil'],a['scale'],a['source'])==(pupil,scale,source))
                        np.testing.assert_allclose(row['held_mse'],before['held_mse'],rtol=1e-7,atol=1e-7)
                    candidates.append(row)
            if name=='baseline':reference=fixed_prediction.copy()
            selected={mode:min([a for a in candidates if a['mode']==mode],key=lambda a:a['training_mse']) for mode in ('D','G','C')}
            if name=='baseline' or name.startswith('cut_'):cut_predictions[name]=fixed_prediction.copy()
            rows.append(dict(key=key,fold=fold,scenario=name,source_count=len(variant['indices']),selected=selected,candidates=candidates,
                fixed_prediction_relative_change=float(np.linalg.norm((fixed_prediction-reference)[score])/max(np.linalg.norm(reference[score]),1e-12))))
            (out/'results.json').write_text(json.dumps(rows,indent=2,allow_nan=False),encoding='utf-8')
            print(key,fold,name,'done',flush=True)
        np.savez_compressed(out/f'{key}_{fold}_fixed.npz',x=x,y=y,score=score,**cut_predictions)
    sources=[base/'series_analysis_02/qc.json',base/'i1_two_motif_02/results.json',base/'i2_robustness_01/results.json']
    sources += [base/f'i1_two_motif_02/{key}.npz' for key in ('B_550_p01','B_600_p01','C_550_p01','C_600_p01')]
    for name in ('nuisance.py','nuisance_check.py','model.py','coherent.py','robustness.py'):
        (out/name).write_bytes(Path(__file__).with_name(name).read_bytes())
    (out/'provenance.json').write_text(json.dumps(dict(protocol='75c355a',inputs=inputs.hashes,derived_inputs={str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},conditions=len(rows),hardware=False),indent=2),encoding='utf-8')
if __name__=='__main__':main()
