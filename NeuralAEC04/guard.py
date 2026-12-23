"""Exploratory causal near-end protection. Preserve the 128-sample output delay."""
import csv,sys
from pathlib import Path
import numpy as np
class Guard:
    def __init__(self):
        self.quiet=0;self.mix=0.
    def step(self,x,d,y):
        self.quiet=self.quiet+1 if np.mean(x*x)<1e-8 else 0
        goal=min(1.,self.mix+.125) if self.quiet>=50 else 0.
        w=np.linspace(self.mix,goal,len(y),endpoint=False)
        self.mix=goal
        return y+w*(d-y)
if __name__=='__main__':
    root,work=map(Path,sys.argv[1:3])
    def power(v):return 10*np.log10(np.mean(v*v)+1e-20)
    with open('guard.csv','w',newline='') as f:
        log=csv.writer(f);log.writerow(['group','seed','model','near_snr','near_diff_dbfs','dt_snr','far_db'])
        with open('../NeuralAEC01/manifest.csv') as meta:
            cases=[r for r in csv.DictReader(meta) if r['group'] in ('test','stress')]
        if '--archive' in sys.argv:cases.append(dict(group='compare',seed='0'))
        for r in cases:
            g,i=r['group'],r['seed'];p=root/g/i
            hist=g=='compare';n=770990 if hist else 96000
            x,d=np.fromfile(p/'pair.bin').reshape(-1,2)[:n].T
            if hist:
                near=slice(304000,368000);far=slice(48000,256000)
            else:
                near=slice(55200,63680);far=slice(12800,int(r['start']))
                s=np.load(p/'truth.npz')['s'];idx=np.arange(n)
                dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
            for m in ['real','complex','tied']:
                y=np.fromfile(work/g/i/(m+'.f32'),dtype='f')
                gate=Guard()
                z=np.concatenate([gate.step(x[j:j+128],d[j:j+128],y[j:j+128]) for j in range(0,n,128)])
                def snr(j):return '' if hist or power(s[j])<=-100 else round(power(s[j])-power(z[j]-s[j]),5)
                log.writerow([g,i,m,snr(near),round(power(z[near]-d[near]),5),'' if hist else snr(dt),round(power(d[far])-power(z[far]),5)])