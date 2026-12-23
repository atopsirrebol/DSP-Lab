from pathlib import Path
import numpy as np,sys,subprocess as sp,csv
def db(x):return 10*np.log10(np.mean(x*x)+1e-20)
def run(p):
    if sys.argv[2]!='-':sp.run([sys.argv[2],p],check=True)
    trace=np.loadtxt(p/'trace.csv',delimiter=',',skiprows=1)
    raw=np.fromfile(p/'pair.bin').reshape(-1,2)
    truth=np.load(p/'truth.npz') if (p/'truth.npz').exists() else None
    n=min(770990,len(raw)-128) if p.name=='original' else 256000
    d=raw[:n,1]
    for k in ['a'+str(i) for i in range(8)]+['w'+str(i) for i in (0,1,8,16,17,18,19)]:
        web=k.startswith('w')
        off=128 if web else 0
        y=np.fromfile(p/(k+'.bin'))[off:off+n]
        assert len(y)==n and np.isfinite(y).all()
        def atten(a,b):
            j=slice(int(a*16000),int(b*16000))
            return db(d[j])-db(y[j])
        mae=ppm=jump=drift=snr=diff=''
        if truth is not None:
            j=slice(96000,176000);s=truth['s'][j]
            snr=db(s)-db(s-y[j])
        if p.name=='original':diff=db((y-d)[304000:368000])
        if web:
            w=np.loadtxt(p/(k+'.csv'),delimiter=',')[:n//64]
            drift=100*np.mean(w[:,2]);events=int(w[:,3].sum())
        else:
            a=trace[trace[:,3]==int(k[1])]
            events=int(sum(a[a[:,0]<n,7]))
            a=a[a[:,0]<256000]
            j=a[:,0]>=192000
            ppm=np.median(a[j,5])
            if truth is not None:
                sel=a[:,0]>=32000
                err=abs(a[sel,4]-truth['tau'][a[sel,0].astype(int)])
                mae=np.mean(err)
                if p.name.startswith('jump'):
                    jump=next(((t-128000)/16 for t,v in a[:,[0,4]] if t>=128000 and abs(v-1808)<4),'')
        yield [p.name,k]+[round(float(z),4) if z!='' else '' for z in [atten(3,16),atten(3,6),atten(8,8.5),atten(12,16),snr,diff,mae,ppm,jump,events,drift,int(sum(abs(y)>=1))]]
with open('metrics.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('scene model all_db early_db transition_db late_db snr_db diff_dbfs mae_samples ppm jump_ms events drift_pct over'.split())
    for p in sorted(Path(sys.argv[1]).iterdir()):
        if (p/'pair.bin').exists():w.writerows(run(p));f.flush()
