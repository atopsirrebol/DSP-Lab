"""Frozen check: a different path, windowed sinc interpolation and unseen rates."""
from pathlib import Path
import sys, csv,subprocess as sp,numpy as np
from scenes import pad,FS
root=Path(sys.argv[1]);root.mkdir(exist_ok=True,parents=True)
n=16*FS;t=np.arange(n)
def sinc_read(x,at):
    j=np.floor(at).astype(int)
    y=np.zeros(n);w=np.zeros(n)
    for i in range(-9,11):
        r=at-j-i
        c=np.sinc(r)*np.sinc(r/10)
        w+=c;y+=c*np.where(j+i>=0,x[np.clip(j+i,0,n-1)],0)
    return y/w
def db(y):return 10*np.log10(np.mean(y*y)+1e-20)
with open('holdout.csv','w',newline='') as f:
    out=csv.writer(f);out.writerow('seed injected model median_ppm late_db snr_db over'.split())
    for seed in (3101,3102,3103):
        rng=np.random.default_rng(seed)
        def src():
            x=rng.normal(0,.034,n)
            for i in range(1,n):x[i]+=.84*x[i-1]
            return x
        x=src();s=.44*src();s[:96000]=0;s[176000:]=0
        v=rng.normal(0,.0015,n)
        h=np.zeros(350);h[[0,55,125,210,345]]=[.61,-.22,.15,.07,-.04]
        for ppm in (180,-420):
            echo=sinc_read(np.convolve(x,h)[:n],t-2176.35-t*ppm*1e-6)
            d=echo+v+s;pad(x,d).tofile(root/'pair.bin')
            sp.run([sys.argv[2],root],check=True)
            tr=np.loadtxt(root/'trace.csv',delimiter=',',skiprows=1)
            for m in (1,3,7):
                y=np.fromfile(root/f'a{m}.bin')[:n]
                z=tr[(tr[:,3]==m)&(tr[:,0]>=192000)&(tr[:,0]<n),5]
                j=slice(96000,176000)
                assert np.isfinite(y).all()
                out.writerow([seed,ppm,'a'+str(m),round(np.median(z),3),round(db(d[192000:])-db(y[192000:]),3),round(db(s[j])-db(y[j]-s[j]),3),sum(abs(y)>=1)])
