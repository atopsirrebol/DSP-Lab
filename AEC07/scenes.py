"""Synthetic only. Run from AEC07, disposable output directory outside the repo."""
from pathlib import Path
import numpy as np,subprocess as sp,sys
FS=16000;B=128;N=FS*6
def scene(seed,split):
    rng=np.random.default_rng(seed);t=np.arange(N)/FS
    def src():
        a=rng.normal(0,1,N)
        a=np.convolve(a,rng.uniform(.35,.94)**np.arange(64),'full')[:N]
        env=np.interp(t,np.linspace(0,6,45),rng.uniform(.15,1,45))
        return a/np.std(a)*rng.uniform(.04,.115)*env
    x=src();s=src()*rng.uniform(.22,1.35)
    kind=seed%4
    start=rng.uniform(1.6,3.5);end=min(5.6,start+rng.uniform(.9,2.4))
    switch=rng.uniform(1.7,4.6) if kind!=3 else start+.35
    near=(t>=start)&(t<end)&(kind>=2)
    s*=near
    def echo():
        h=np.zeros(480);i=int(rng.integers(12,105))
        h[i]=rng.choice([-1,1])*rng.uniform(.35,.89)
        h[i+int(rng.integers(25,140))]=rng.uniform(-.3,.3)
        h[i+int(rng.integers(160,340))]=rng.uniform(-.15,.15)
        if split=='dense' or (split=='train' and rng.random()<.25):
            v=rng.normal(size=350)*np.exp(-np.arange(350)/100)
            h[i:i+350]+=v/np.linalg.norm(v)*(.32 if split=='dense' else .13)
        return np.convolve(x,h)[:N]
    a=echo();b=echo()
    change=(kind%2==1)&(t>=switch)
    d=s+np.where(change,b,a)+rng.normal(0,rng.uniform(.0003,.0025),N)
    label=np.column_stack((near,change&(t<switch+.512)))[B-1::B]
    return x,d,s,label
def make(p,seed,split,exe):
    p.mkdir(exist_ok=True,parents=True)
    x,d,s,label=scene(seed,split)
    np.column_stack((x,d)).tofile(p/'pair.bin');s.tofile(p/'target.bin')
    sp.run([exe,p],check=True)
    v=np.fromfile(p/'examples.bin').reshape(-1,117)
    assert len(v)==len(label) and np.isfinite(v).all()
    return v[:,:101],np.column_stack([v[:,101:],label])
if __name__=='__main__':
    root=Path(sys.argv[1])
    for split,begin,count in [('train',1000,128),('test',3000,32),('dense',4000,32)]:
        pairs=[make(root/str(j),j,split,sys.argv[2]) for j in range(begin,begin+count)]
        np.savez(root/(split+'.npz'),x=np.vstack([v[0] for v in pairs]),y=np.vstack([v[1] for v in pairs]))
        print(split,flush=True)
