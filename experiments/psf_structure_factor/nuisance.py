"""Fixed one-factor scenarios, never a per-peak geometry fit."""
import numpy as np

def scenarios(indices, positions, wave, gaussian_widths, rectangle_widths):
    design=np.c_[indices,np.ones(len(indices))]
    mapping=np.linalg.lstsq(design,positions,rcond=None)[0]
    np.testing.assert_allclose(design@mapping,positions,atol=1e-8)
    base=dict(indices=indices,positions=positions,widths=np.array(gaussian_widths),family='gaussian')
    result={'baseline':base}
    for axis in (0,1):
        for sign in (-1,1):
            delta=np.zeros(2);delta[axis]=sign*.5
            result[f'shift_{axis}_{sign}']={**base,'positions':positions+delta}
    result['rectangle']={**base,'family':'rectangle','widths':np.array(rectangle_widths)}
    for factor in (.9,1.1):result[f'width_{factor}']={**base,'widths':base['widths']*factor}
    ij=np.array([(m,n) for m in range(-60,61) for n in range(-60,61)])
    pos=np.c_[ij,np.ones(len(ij))]@mapping
    for radius in (.10,.18,.22):
        keep=np.linalg.norm(pos,axis=1)<radius*wave
        result[f'cut_{radius}']={**base,'indices':ij[keep],'positions':pos[keep]}
    return result
