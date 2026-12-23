"""Run from AEC05. Temporary float audio is written outside the repository."""
from pathlib import Path
import sys,numpy as np,subprocess as sp,csv,wave,shutil
fs=16000;n=15*fs;t=132800
root=Path(sys.argv[4]).resolve();root.mkdir(parents=True,exist_ok=True)
def scene(case,seed):
    rng=np.random.default_rng(seed)
    def src():
        a=rng.normal(0,.05,n)
        for i in range(1,n):a[i]+=.76*a[i-1]
        return a
    x=src();s=src()
    if case=='voice':
        raw=np.fromfile(sys.argv[5]).reshape(-1,2)
        x=raw[:n,0]*.5;s=np.resize(raw[19*fs:23*fs,1],n)*.5
    x[80000:112000]*=.003
    s[:80000]=0;s[176000:]=0
    if case=='far':s[:]=0
    if case=='talk':s[:t]=0
    d=s+rng.normal(0,.001,n)
    def path(a,b,c):return -.78*np.roll(x,a)+.27*np.roll(x,b)+.15*np.roll(x,c)
    echo=path(55,106,368);echo[:368]=0
    new=path(110,280,400)
    if case=='talk':new=echo
    if case=='gain':new=1.6*echo
    if case=='delay':new=path(135,186,448)
    if case=='wall':new=path(55,160,300)
    if case=='drift':
        i=np.arange(n);new=np.interp(i-.0003*(i-t),i,echo)
    if case=='dense':
        h=rng.normal(size=410)*np.exp(-np.arange(410)/170)
        new=new+np.convolve(x,.5*h/np.linalg.norm(h))[:n]
    echo[t:]=new[t:];d+=echo
    return x,d,s,echo
def db(x):return 10*np.log10(x+1e-18)
def run(case,seed):
    x,d,s,echo=scene(case,seed)
    p=root/(case+str(seed));p.mkdir(exist_ok=True)
    np.pad(np.column_stack([x,d]),((0,2560-n%2560),(0,0))).tofile(p/'pair.bin')
    sp.run([sys.argv[1],str(p)],check=True)
    sp.run([sys.argv[3],p/'pair.bin',p/'w.bin','0'],check=True)
    for m in ['m0','m1','m2','m3','m4','m5','m6','w']:
        alarm=''
        if m!='w':
            shutil.copyfile(p/(m+'.bin'),p/'mdf3.bin')
            sp.run([sys.argv[2],str(p)],check=True)
            shutil.copyfile(p/'q6.bin',p/(m+'post.bin'))
            if m not in ['m0','m5']:
                with open(p/(m+'.csv')) as f:
                    events=[int(r['block'])*128 for r in csv.DictReader(f) if r['event']=='2']
                alarm=next(((i-t)/16 for i in events if t<=i<t+32000),'')
        for end in (['w'] if m=='w' else [m,m+'post']):
            off=0 if end==m and m!='w' else 128
            y=np.fromfile(p/(end+'.bin'))[off:off+n]
            assert len(y)==n and np.isfinite(y).all()
            def score(i,j):
                a=slice(i,j)
                return db(np.mean(echo[a]**2))-db(np.mean((s[a]-y[a])**2))
            v=[score(i,i+2048) for i in range(t,11*fs-2048+1,2048)]
            rec=next(((j+2)*128 for j in range(len(v)-1) if min(v[j:j+2])>=10),'')
            a=slice(7*fs,11*fs)
            snr=db(np.mean(s[a]**2))-db(np.mean((s[a]-y[a])**2)) if case!='far' else ''
            yield [case,seed,end,alarm,rec,*[round(v,4) if v!='' else '' for v in [snr,score(t,t+8192),score(t+8192,11*fs)]],int(sum(abs(y)>=1))]
with open('metrics.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('case seed model alert_ms recovery_ms snr_db early_db late_db over'.split())
    for case in 'shift talk gain delay wall far drift dense'.split()+(['voice'] if len(sys.argv)>5 else []):
        for seed in ([712,1501,1502] if case in ['shift','talk','dense'] else [712]):
            w.writerows(run(case,seed));f.flush();print(case,seed,flush=True)
