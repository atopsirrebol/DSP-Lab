"""Build three fresh double-talk stress cases. All audio remains local."""
import numpy as np,sys,wave
from pathlib import Path
def wav(p,v):
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE',''))
        w.writeframes(np.rint(v*32768).astype('<i2').tobytes())
root=Path(sys.argv[1])
orig=np.fromfile(root/'pair.bin').reshape(-1,2)
for seed,name in enumerate(['weak','shift','speech','late'],711):
    rng=np.random.default_rng(seed)
    n=240000
    def noise():
        a=rng.normal(0,.05,n)
        for i in range(1,n):a[i]+=.76*a[i-1]
        return a
    x=noise();s=noise()
    if name in ['weak','late']:s*=.18
    if name=='late':s[:112000]=0
    if name=='speech':
        x=orig[:n,0]*.5
        s=np.resize(orig[19*16000:23*16000,1],n)*.5
    x[80000:112000]*=.003
    s[:80000]=0;s[176000:]=0
    d=s+rng.normal(0,.001,n)
    h=lambda a,b,c:-.78*np.roll(x,a)+.27*np.roll(x,b)+.15*np.roll(x,c)
    echo=h(55,106,368);echo[:368]=0
    if name=='shift':echo[132800:]=h(110,280,400)[132800:]
    d+=echo
    assert max(abs(d))<1
    path=root.parent/name
    path.mkdir(exist_ok=True)
    wav(path/'clean.wav',s)
    np.pad(np.column_stack([x,d]),((0,2560-n%2560),(0,0))).tofile(path/'pair.bin')
    (path/'length.txt').write_text(str(n))
