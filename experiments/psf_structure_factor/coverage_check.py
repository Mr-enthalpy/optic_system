"""Native crop coverage and repeat-signal audit, explicitly not a full-frame audit."""
import argparse, hashlib, json, sys
from pathlib import Path
import numpy as np


def statistics(raw, darks, mask):
    if not mask.any():
        return {'pixels': 0}
    light = raw[:, mask].mean(1)
    dark = [d[:, mask].mean(1) for d in darks]
    offset = np.mean([d.mean() for d in dark])
    se = np.sqrt(light.var(ddof=1)/len(light)+sum(d.var(ddof=1)/len(d)/len(dark)**2 for d in dark))
    return dict(pixels=int(mask.sum()), mean_dn=float(light.mean()-offset),
                conditional_se=float(se), repeat_means_dn=(light-offset).tolist(),
                dark_end_minus_start=float(dark[-1].mean()-dark[0].mean()) if len(dark)>1 else None)


def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    base=args.input.resolve();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    sys.path.insert(0,str(base));from analyse_series import Inputs,read,guard
    inputs=Inputs(base);qc=read(base/'series_analysis_02/qc.json');rows=[]
    for pose in 'BC':
      for wave in (550,600):
        key=f'{pose}_{wave}_p01';info=qc[f'{pose}_{wave}'];z=np.load(base/f'i1_two_motif_02/{key}.npz')
        transform=np.linalg.lstsq(np.c_[z['indices'],np.ones(len(z['indices']))],z['positions'],rcond=None)[0]
        ij=np.array([(i,j) for i in range(-60,61) for j in range(-60,61)])
        positions=np.c_[ij,np.ones(len(ij))]@transform
        for kind in ('primary','offaxis'):
          roi=f'{pose}_{kind}';rect=inputs.rect(roi);yy,xx=np.mgrid[0:rect[3]:2,1:rect[2]:2];xx=xx+rect[0];yy=yy+rect[1]
          center=info['center_xy'] if kind=='primary' else [rect[0]+rect[2]/2,rect[1]+rect[3]/2]
          r=np.hypot(xx-center[0],yy-center[1]);edges=np.array([.09,.14,.18,.22,.28])*wave if kind=='primary' else np.array([32,64,96])
          for t in (25600,102400,400000):
            allraw=inputs.stack(info['source_label'],t,roi);raw=allraw[:,::2,1::2];darks=[d[:,::2,1::2] for d in inputs.dark(t,roi,info['source_label'])]
            safe=(~guard(allraw))[::2,1::2]&(raw.max(0)<1000)
            for lo,hi in zip(edges[:-1],edges[1:]):
              mask=(r>=lo)&(r<hi);row=dict(key=key,roi=kind,exposure_us=t,radial_px=[float(lo),float(hi)],geometric_pixels=int(mask.sum()),safe_fraction=float(safe[mask].mean()),**statistics(raw,darks,mask&safe))
              # Entire ring fits within native crop; otherwise flag geometric truncation.
              row['ring_inside_crop']=bool(min(center[0]-rect[0],rect[0]+rect[2]-center[0],center[1]-rect[1],rect[1]+rect[3]-center[1])>=hi)
              if kind=='primary':
                nodes=positions[(np.linalg.norm(positions,axis=1)>=lo)&(np.linalg.norm(positions,axis=1)<hi)]
                contrasts=[];dc=[[] for d in darks]
                for point in nodes:
                  distance=np.hypot(xx-info['center_xy'][0]-point[0],yy-info['center_xy'][1]-point[1]);a=(distance<=2)&safe;b=(distance>=3)&(distance<4)&safe
                  if a.sum()<2 or b.sum()<3:continue
                  contrasts.append(raw[:,a].mean(1)-raw[:,b].mean(1))
                  for j,d in enumerate(darks):dc[j].append(d[:,a].mean(1)-d[:,b].mean(1))
                if contrasts:
                  c=np.array(contrasts);dd=[np.array(d) for d in dc];net=c-np.mean([d.mean(1) for d in dd],axis=0)[:,None]
                  per=c.mean(0);darkper=[d.mean(0) for d in dd];se=np.sqrt(per.var(ddof=1)/len(per)+sum(d.var(ddof=1)/len(d)/len(dd)**2 for d in darkper))
                  row['lattice_contrast']=dict(nodes=len(c),positive_all_frames=int((net>0).all(1).sum()),mean_dn=float(net.mean()),conditional_se=float(se),dark_endpoint_difference=float(darkper[-1].mean()-darkper[0].mean()) if len(dd)>1 else None)
              rows.append(row)
    (out/'results.json').write_text(json.dumps(rows,indent=2,allow_nan=False),encoding='utf-8')
    (out/'provenance.json').write_text(json.dumps(dict(protocol='3fd3b3b',scope='local native crops only; full frames unavailable at initial SSH attempt',inputs=inputs.hashes),indent=2),encoding='utf-8')
    (out/'coverage_check.py').write_bytes(Path(__file__).read_bytes())
    print('completed',len(rows),'crop/exposure/ring rows')


if __name__=='__main__':main()
