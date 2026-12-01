"""Opt-in I2 validation, no hardware. Existing I1 raw-domain coordinates are required."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import argparse,json,sys,hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from model import motif_amplitude,fit_positive_signal_signed_background as fit
from coherent import fields,intensity
from robustness import source_grid,angular_metric

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 base=a.input.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
 sys.path.insert(0,str(base));from analyse_series import Inputs,read,guard
 inputs=Inputs(base);qc=read(base/'series_analysis_02/qc.json');old=read(base/'i1_two_motif_02/results.json');rows=[]
 for pose in 'BC':
  for wave in (550,600):
   key=f'{pose}_{wave}_p01';z=np.load(base/f'i1_two_motif_02/{key}.npz');x=z['x'];y=z['y'];ij=z['indices'];pos=z['positions'];info=qc[f'{pose}_{wave}'];roi=pose+'_primary';rect=inputs.rect(roi)
   yy,xx=np.mgrid[0:rect[3]:2,1:rect[2]:2];xx=xx+rect[0]-info['center_xy'][0];yy=yy+rect[1]-info['center_xy'][1];rr=np.hypot(xx,yy)/wave
   raw={t:inputs.stack(info['source_label'],t,roi) for t in (25600,102400)};safe=(rr>=.025)&(rr<.09)
   for v in raw.values():safe&=((~guard(v))&(v.max(0)<1000))[::2,1::2]
   np.testing.assert_allclose(xx[safe],x);np.testing.assert_allclose(yy[safe],y)
   bg=np.c_[np.ones(len(x)),x/(.09*wave),y/(.09*wave)];check=(np.floor((x+1000)/8).astype(int)+np.floor((y+1000)/8).astype(int))%2
   saved={}
   for t in (102400,):
    v=raw[t][:,::2,1::2][:,safe];ds=[d[:,::2,1::2][:,safe] for d in inputs.dark(t,roi,info['source_label'])]
    w=1/np.sqrt(v[::2].var(0,ddof=1)/3+sum(d.var(0,ddof=1)/(len(d)*len(ds)**2) for d in ds)+.25)
    train_y=z[f'{t}_train'];test_y=z[f'{t}_test']
    for fold in (0,1):
     train=check==fold;score=~train;seed=next(r for r in old if r['key']==key and r['exposure_us']==t and r['fold']==fold and r['family']=='gaussian' and r['mode']=='P')
     env=motif_amplitude(ij,seed['widths']);candidates=[]
     def solve(A):
      amp,b,pred=fit(A,bg,train_y,w,train);return float(np.mean(((train_y-pred)[train]*w[train])**2)),amp,b,pred
     for pupil in ('square','circle'):
      for scale in (2.5,4.,6.,8.,12.):
       modes=source_grid(x,y,pos,ij,env,scale,0.,pupil)
       for source,m in modes.items():
        for mode in ('D','G','C'):
         pars=None
         if mode=='C':
          def obj(v):return solve(intensity(m,np.exp(v[0]),v[1])[:,None])[0]
          runs=[minimize(obj,[0,ph],bounds=[(-4.605170186,2.302585093),(-np.pi,np.pi)],method='L-BFGS-B') for ph in (-2.,0.,2.)]
          valid=[r for r in runs if r.success and np.isfinite(r.fun)]
          if not valid:raise RuntimeError('no converged solution')
          best=min(valid,key=lambda r:r.fun);pars=[float(np.exp(best.x[0])),float(best.x[1])];A=intensity(m,*pars)[:,None]
         else:A=m[:,:2] if mode=='D' else m[:,2:4]
         loss,amp,b,pred=solve(A);res=test_y-pred
         sectors=[float(res[score&(x*sx>=0)&(y*sy>=0)].mean()) for sx,sy in ((-1,-1),(-1,1),(1,-1),(1,1))]
         candidates.append(dict(mode=mode,pupil=pupil,source=source,scale=scale,beta=0.,angular=angular_metric(x,y,res,score,wave),short_transfer_mse=float(np.mean((z['25600_test'][score]-pred[score]/4)**2)),parameters=pars,training_mse=loss,held_mse=float(np.mean((res[score]*w[score])**2)),sector_mean_rms=float(np.sqrt(np.mean(np.array(sectors)**2))),ratio=float(pars[0]**2 if pars else amp[1]/amp[0]) if (pars or amp[0]>1e-12) else None,amp=amp.tolist(),background=b.tolist()))
     selected={mode:min([r for r in candidates if r['mode']==mode],key=lambda r:r['training_mse']) for mode in ('D','G','C')}
     c=selected['C'];same=[r for r in candidates if all(r[k]==c[k] for k in ('pupil','scale','source'))]
     shape_selected={shape:{mode:min([r for r in candidates if r['mode']==mode and r['pupil']==shape],key=lambda r:r['training_mse']) for mode in ('D','G','C')} for shape in ('square','circle')}
     sensitivity={}
     for mode,vv in selected.items():
      mm=source_grid(x,y,pos,ij,env,vv['scale'],.1,vv['pupil'])[vv['source']]
      if mode=='C':
       def obj(v):return solve(intensity(mm,np.exp(v[0]),v[1])[:,None])[0]
       runs=[minimize(obj,[0,ph],bounds=[(-4.605170186,2.302585093),(-np.pi,np.pi)],method='L-BFGS-B') for ph in (-2.,0.,2.)]
       valid=[r for r in runs if r.success and np.isfinite(r.fun)]
       if not valid:raise RuntimeError('sensitivity convergence failure')
       best=min(valid,key=lambda r:r.fun);aa=intensity(mm,np.exp(best.x[0]),best.x[1])[:,None]
      else:aa=mm[:,:2] if mode=='D' else mm[:,2:4]
      loss,amp,bb,pp=solve(aa);sensitivity[mode]=dict(held_mse=float(np.mean(((test_y-pp)[score]*w[score])**2)),angular=angular_metric(x,y,test_y-pp,score,wave))
     row=dict(key=key,exposure_us=t,fold=fold,selected=selected,shape_selected=shape_selected,same_configuration={r['mode']:r for r in same},candidates=candidates,beta_point1=sensitivity)
     rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2,allow_nan=False),encoding='utf-8');print(key,t,fold,'C/D',c['held_mse']/selected['D']['held_mse'],flush=True)
   np.savez_compressed(out/f'{key}.npz',x=x,y=y,**saved)
 (out/'provenance.json').write_text(json.dumps(dict(inputs=inputs.hashes,protocol='d933e6d',status='conditional square/circular pupils with incoherent source modes, not physical admission'),indent=2),encoding='utf-8')
 for name in ('coherent.py','robustness_check.py','robustness.py','model.py'):(out/name).write_bytes(Path(__file__).with_name(name).read_bytes())
 hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir() if f.is_file()};(out/'sha256.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
if __name__=='__main__':main()
