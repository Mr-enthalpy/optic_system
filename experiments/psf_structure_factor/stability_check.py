"""Preregistered same-model cancellation audit; private read-only inputs."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import argparse,json,sys,hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from model import motif_amplitude
from coherent import intensity
from robustness import source_grid,angular_metric
from nuisance import scenarios
from stability import difference_moments,stable_intensity

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    base=args.input.resolve();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    sys.path.insert(0,str(base));from analyse_series import Inputs,read,guard
    inputs=Inputs(base);qc=read(base/'series_analysis_02/qc.json');old=read(base/'i1_two_motif_02/results.json');prior=read(base/'i2_robustness_01/results.json');nuis=read(base/'i2_nuisance_01/results.json');rows=[]
    for previous in [v for v in prior if v['key'] in ('C_550_p01','C_600_p01') and v['fold']==1]:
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
        frozen=previous['selected']['C'];source=frozen['source'];scale=frozen['scale']
        bw=bg[train]*w[train,None];yw=train_y[train]*w[train]
        Q=np.linalg.qr(bw)[0];py=yw-Q@(Q.T@yw)
        def solve(a):
            aw=a[train]*w[train];pa=aw-Q@(Q.T@aw);den=pa@pa
            if den<=1e-30: return 1e30,0.,np.zeros(3),np.zeros(len(x))
            amp=max(0.,pa@py)/den;b=np.linalg.lstsq(bw,yw-aw*amp,rcond=None)[0];pred=a*amp+bg@b
            return float(np.mean(((train_y-pred)[train]*w[train])**2)),amp,b,pred
        for name in ('baseline','cut_0.18','cut_0.22'):
            v=variants[name];env=motif_amplitude(v['indices'],v['widths'],v['family'])
            m=difference_moments(x,y,v['positions'],v['indices'],env,scale,source)
            om=source_grid(x,y,v['positions'],v['indices'],env,scale,0.,'square')[source]
            before=next(v for v in nuis if v['key']==key and v['fold']==fold and v['scenario']==name)['selected']['C']
            def objective(t):return solve(stable_intensity(m,np.exp(t[0]),t[1]))[0]
            starts=[[0.,ph] for ph in (-2.,0.,2.)]+[[np.log(c['parameters'][0]),c['parameters'][1]] for c in (frozen,before)]
            runs=[]
            for t0 in starts:
                r=minimize(objective,t0,method='L-BFGS-B',bounds=[(np.log(.01),np.log(10.)),(-np.pi,np.pi)])
                runs.append(dict(method='LBFGS',x=r.x.tolist(),loss=float(r.fun),success=bool(r.success)))
            def scaled(t):return objective([np.log(1+t[0]/1000),np.pi-t[1]/1000])
            for c in (frozen,before):
                t0=np.array([(c['parameters'][0]-1)*1000,(np.pi-abs(c['parameters'][1]))*1000])
                simplex=np.array([t0,t0+[max(abs(t0[0])*.1,.01),0],t0+[0,max(abs(t0[1])*.1,.01)]])
                r=minimize(scaled,t0,method='Nelder-Mead',bounds=[(-990,9000),(0,np.pi*1000)],options={'initial_simplex':simplex,'maxiter':3000,'xatol':1e-8,'fatol':1e-8})
                xx=[float(np.log(1+r.x[0]/1000)),float(np.pi-r.x[1]/1000)]
                runs.append(dict(method='scaled_NM',x=xx,loss=float(r.fun),success=bool(r.success)))
            best=min(runs,key=lambda v:v['loss']);par=[float(np.exp(best['x'][0])),best['x'][1]]
            a=stable_intensity(m,*par);loss,amp,b,pred=solve(a)
            checks={}
            for label,params in [('old',before['parameters']),('best',par)]:
                aa=stable_intensity(m,*params);oo=intensity(om,*params)
                checks[label]={'relative_intensity_difference':float(np.linalg.norm(aa-oo)/np.linalg.norm(aa)),'stable_training':solve(aa)[0],'expanded_training':solve(oo)[0], 'expanded_negative_pixels':int((oo<0).sum())}
            mq=difference_moments(x,y,v['positions'],v['indices'],env,scale,source,quadrature=6)
            aq=stable_intensity(mq,*par)
            perturb=[]
            for eps in (1e-6,1e-4,1e-2):
                for sign in (-1,1):
                    rr=par[0]+sign*eps;aa=stable_intensity(m,rr,par[1]);fitloss,ap,bp,pp=solve(aa)
                    perturb.append(dict(delta_modulus=sign*eps,loss=fitloss,fixed_signal_change=float(np.linalg.norm(aa-a)/np.linalg.norm(a)),refit_prediction_change=float(np.linalg.norm(pp-pred)/np.linalg.norm(pred)),amp=ap))
            row=dict(key=key,scenario=name,parameters=par,amp=amp,background=b.tolist(),training=loss,old_training=before['training_mse'],held=float(np.mean(((test_y-pred)[score]*w[score])**2)),angular=angular_metric(x,y,test_y-pred,score,wave),runs=runs,checks=checks,quadrature_4_6=float(np.linalg.norm(aq-a)/np.linalg.norm(a)),perturb=perturb,cancellation=float(np.linalg.norm(a)/np.linalg.norm(om[:,2]+par[0]**2*om[:,3])))
            rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2,allow_nan=False),encoding='utf-8')
            np.savez_compressed(out/f'{key}_{name}.npz',x=x,y=y,score=score,prediction=pred,moments=m,parameters=par)
            print(key,name,loss,'old',before['training_mse'],flush=True)
    files=[base/'i2_nuisance_01/results.json',base/'i2_robustness_01/results.json',base/'i1_two_motif_02/results.json',base/'series_analysis_02/qc.json']
    files += [base/f'i1_two_motif_02/{key}.npz' for key in ('C_550_p01','C_600_p01')]
    (out/'provenance.json').write_text(json.dumps({'protocol':'3fd3b3b','inputs':inputs.hashes,'derived':{str(f.relative_to(base)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}},indent=2),encoding='utf-8')
    for name in ('stability.py','stability_check.py','model.py','coherent.py','robustness.py','nuisance.py'):(out/name).write_bytes(Path(__file__).with_name(name).read_bytes())
if __name__=='__main__':main()
