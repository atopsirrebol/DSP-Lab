"""Counterfactual delay steps applied to existing audio. Not physical movements."""
from common import *
a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
nets={'v9':Live(),'full':Fast(),'buffered':Fast(buffered=True)}
with open('probe.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('time added_samples method first250 next500 hit_ms'.split())
    for j,step in enumerate([96,192,320,96,192,320]):
        start=16000*(5+2*j)
        b=a[:,start-64000:start+16000].copy()
        b[1,64000:]=a[1,start-step:start+16000-step]
        for k in ['aec3',*nets]:
            y=aec(b,'probe') if k=='aec3' else run(nets[k],b)
            hit=''
            if isinstance(nets.get(k),Fast):
                hits=[(r[0]+1)*16-4000 for r in nets[k].trace if r[5] and 4000<(r[0]+1)*16<=4250]
                if hits:hit=hits[0]
            w.writerow([start/16000,step,k,erle(b[1,64000:68000],y[64000:68000]),erle(b[1,68000:76000],y[68000:76000]),hit])
        f.flush()
