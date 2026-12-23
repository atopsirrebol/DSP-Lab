import csv,sys,subprocess as sp,wave
import numpy as np
from pathlib import Path
def db(x):return 10*np.log10(np.mean(x*x)+1e-20)
def run(folder,case):
    p=Path(folder)
    n=int((p/'length.txt').read_text())
    d=np.fromfile(p/'pair.bin')[1::2][:n]
    if case!='real':
        with wave.open(str(p/'clean.wav')) as f:s=np.frombuffer(f.readframes(n),'<i2')/32768.
    sp.run([sys.argv[1],folder],check=True)
    for k in ['p10','w0','w10','w11','w12','w13','w14','w15','q0','q1','q2','q3','q4','q5','q6']:
        path=p/(k+'.bin')
        if k.startswith('w') and sys.argv[2]!='-':
            sp.run([sys.argv[2],p/'pair.bin',path,k[1:]],check=True)
            if k=='w0' and (p/'aec3.bin').exists():assert path.read_bytes()==(p/'aec3.bin').read_bytes()
        y=np.fromfile(path)[128:128+n]
        assert len(y)==n and np.isfinite(y).all()
        def score(a,b,near=False):
            j=slice(a*16000,b*16000)
            return db(s[j])-db(y[j]-s[j]) if near else db(d[j])-db(y[j])
        v=[score(3,16),score(26,44),score(46,48),db((d-y)[304000:368000])] if case=='real' else [score(2,5),score(7,11,True),score(8,10,True),'']
        yield [case,k,*[round(x,4) if x!='' else '' for x in v],int(sum(abs(y)>=1))]
with open('results.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['case','id','far','mix_or_dt','end_or_mid','near_diff','over'])
    for folder,case in zip(sys.argv[3:],'real synth weak shift speech late'.split()):
        w.writerows(run(folder,case))


