"""Case names encode perturbations. No clean speech is inferred from recordings."""
from pathlib import Path
import sys, numpy as np, subprocess as sp
FS=16000
def cases(pair=None):
    if pair is not None:
        r=np.fromfile(pair).reshape(-1,2)
        assert len(r)>=48*FS
        yield 'original',r,None,None
        x,d=r[:16*FS].T
        for name in ['fixed80','jump','p300','n300','gap','p50','p500','fixed300','jitter']:
            extra=delay(name,len(x))
            m=np.interp(np.arange(len(x))-extra,np.arange(len(x)),d,left=0)
            ref=x.copy()
            if name=='gap':ref[8*FS:8*FS+960]=0
            yield name,pad(ref,m),None,None
    for seed in (606,607,608):
        rng=np.random.default_rng(seed)
        n=16*FS
        def src():
            a=rng.normal(0,.04,n)
            for i in range(1,n):a[i]+=.75*a[i-1]
            return a
        x=src();s=src()*.55
        s[:6*FS]=0;s[11*FS:]=0
        noise=rng.normal(0,.001,n)
        for name in ['jump','p300','n300','fixed300','jitter']:
            tau=delay(name,n)+48
            t=np.arange(n)
            echo=sum(a*np.interp(t-tau-k,t,x,left=0) for a,k in [(-.72,0),(.21,69),(.1,220)])
            yield name+'_'+str(seed),pad(x,echo+noise+s),tau,s
def pad(x,d):
    return np.pad(np.column_stack([x,d]),((0,2560-len(x)%2560),(0,0)))
def delay(name,n):
    t=np.arange(n)
    if name=='jump':return np.where(t<8*FS,960.,1760.)
    if name=='jitter':return 1280+np.repeat(np.random.default_rng(610).integers(-2,3,32),8000)[:n]*160
    if name=='fixed300':return np.full(n,4800.)
    ppm=int(name[1:])*(-1 if name[0]=='n' else 1) if name[0] in 'pn' else 0
    return 1280+t*(ppm/1e6)
def web(p,exe):
    for m in (0,1,8,16,17,18,19):
        with (p/f'w{m}.csv').open('wb') as out:
            sp.run([exe,p/'pair.bin',p/f'w{m}.bin',str(m)],stdout=out,check=True,stderr=sp.DEVNULL)
if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True,parents=True)
    for name,pair,tau,s in cases(sys.argv[3] if len(sys.argv)>3 else None):
        p=root/name;p.mkdir(exist_ok=True)
        pair.tofile(p/'pair.bin')
        if tau is not None:np.savez(p/'truth.npz',tau=tau,s=s)
        web(p,sys.argv[2])
        print(name,flush=True)
