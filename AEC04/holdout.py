"""Frozen check: python validate.py DIR bench.exe post.exe tail.exe"""
from pathlib import Path
import sys,numpy as np,subprocess,csv
root=Path(sys.argv[1]);root.mkdir(exist_ok=True)
n=240000
def db(a):return 10*np.log10(np.mean(a*a)+1e-18)
with open('check.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['seed','level','method','atten_db','snr_db','over'])
    for seed in [4041,4042,4043]:
        rng=np.random.default_rng(seed)
        def src():
            a=rng.normal(0,.045,n)
            for j in range(1,n):a[j]+=.82*a[j-1]
            return a
        x=src();s=src();s[:112000]=0;s[176000:]=0
        echo=np.convolve(x,np.r_[np.zeros(80),.65,np.zeros(53),-.28,np.zeros(195),.1])[:n]
        h=rng.normal(size=4800)*np.exp(-np.arange(4800)/900)
        h*=.06/np.linalg.norm(h)
        echo+=np.convolve(x,np.r_[np.zeros(640),h])[:n]
        noise=rng.normal(0,.002,n)
        for level in [.18,.8]:
            clean=level*s;d=clean+echo+noise
            np.pad(np.column_stack([x,d]),((0,2560-n%2560),(0,0))).tofile(root/'pair.bin')
            for exe in sys.argv[2:5]:subprocess.run([exe,str(root)],check=True)
            for k in ('p10','q0','q2','q4','q6'):
                off=0 if k=='mdf4' else 128
                y=np.fromfile(root/(k+'.bin'))[off:off+n]
                assert len(y)==n and np.isfinite(y).all()
                a=slice(32000,80000);b=slice(112000,176000)
                w.writerow([seed,level,k,round(db(d[a])-db(y[a]),4),round(db(clean[b])-db(clean[b]-y[b]),4),int(sum(abs(y)>=1))])
