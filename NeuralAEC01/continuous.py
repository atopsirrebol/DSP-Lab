"""Frozen diagnostic: continuous playback and hard clipping, no fixed silent second."""
from mix import *
root=Path(sys.argv[1]);dev=bank(root,'dev');exe=sys.argv[2]
def db(y):return 10*np.log10(np.mean(y*y)+1e-20)
def run(seed):
    rng=np.random.default_rng(seed)
    far,near=rng.choice(list(dev),2,replace=False)
    x=.065*read_voice(dev[far],rng)[0]
    s=read_voice(dev[near],rng)[0]
    start=int(rng.uniform(1,2.6)*FS);end=int(rng.uniform(4.4,5.8)*FS)
    s[:start]=0;s[end:]=0
    lag=int(rng.integers(20,220));h=rir(rng,rng.uniform(.18,.46),.24)
    z=np.clip(x,-.09,.09)
    e=np.r_[np.zeros(lag),conv(z,h)][:N]
    ser=[-10,-5,0,5,10][seed%5];j=slice(start,end)
    s*=rms(e[j])*10**(ser/20)/rms(s[j])
    d=s+e+rng.normal(0,.0007,N)
    common=max(1.,np.max(abs(d))/.94);s/=common;d/=common;x/=common
    p=root/'continuous'/str(seed);p.mkdir(parents=True,exist_ok=True)
    np.pad(np.column_stack((x,d)),((0,B),(0,0))).tofile(p/'pair.bin')
    rows=[]
    for name in ['old','plain','full','balanced']:
        sp.run([exe,p,'../AEC07/weights.txt' if name=='old' else name+'.txt'],check=True)
        y=np.fromfile(p/'net.bin')[B:B+N]
        assert len(y)==N and np.isfinite(y).all()
        rows.append([seed,ser,name,round(db(s[j])-db(y[j]-s[j]),4),int(sum(abs(y)>=1))])
    return rows
with open('continuous.csv','w',newline='') as f,ThreadPoolExecutor(4) as pool:
    w=csv.writer(f);w.writerow(['seed','ser','model','dt_snr','over'])
    for rows in pool.map(run,range(60000,60025)):w.writerows(rows)
