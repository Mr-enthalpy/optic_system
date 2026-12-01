import numpy as np
from experiments.psf_structure_factor.nuisance import scenarios

def test_scenarios_preserve_labels_and_nested_cutoffs():
    ij=np.array([(m,n) for m in range(-20,21) for n in range(-20,21)])
    pos=ij@np.array([[4.,.1],[0.,6.]])+[.2,-.3]
    keep=np.linalg.norm(pos,axis=1)<.14*550;ij=ij[keep];pos=pos[keep]
    s=scenarios(ij,pos,550,[.05,.07],[.1,.2]);assert len(s)==11
    for axis in (0,1):
        for sign in (-1,1):
            v=s[f'shift_{axis}_{sign}'];np.testing.assert_array_equal(v['indices'],ij)
            d=np.zeros_like(pos);d[:,axis]=sign*.5;np.testing.assert_allclose(v['positions'],pos+d)
    sets=[set(map(tuple,s[k]['indices'])) for k in ('cut_0.1','baseline','cut_0.18','cut_0.22')]
    assert all(a<b for a,b in zip(sets[:-1],sets[1:]))
    assert all((0,0) in a for a in sets)
