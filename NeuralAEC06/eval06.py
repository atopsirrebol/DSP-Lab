from core import *
import subprocess
work=Path(sys.argv[3]);work.mkdir(parents=True,exist_ok=True)
with open('../NeuralAEC01/manifest.csv') as f:
    cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
if '--archive' in sys.argv:cases.append(dict(group='compare',seed='0'))
def db(a):return 10*np.log10(np.mean(a.astype(float)**2)+1e-20)
@t.no_grad()
def evaluate(name):
    m=get(name if name in ('scratch','fine') else 'official')
    with open(name+'_scores.csv','w',newline='') as f:
        log=csv.writer(f);log.writerow('group seed method dt_snr far_db near_snr near_change_dbfs peak over'.split())
        for r in cases:
            g,i=r['group'],r['seed'];p=root/g/i;dest=work/g/i
            dest.mkdir(parents=True,exist_ok=True)
            hist=g=='compare';n=770990 if hist else 96000
            x,d=pair(p)[:,:n]
            if name=='aec3':
                np.pad(np.fromfile(p/'pair.bin').reshape(-1,2)[:n],((0,640-n%640),(0,0))).tofile(dest/'pair.bin')
                subprocess.run([sys.argv[4],dest/'pair.bin',dest/'aec.bin']+(['0'] if '--lab' in sys.argv else []),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                y=np.fromfile(dest/'aec.bin')[128:128+n]
            else:
                pad=(-n)%256
                a,b=t.nn.functional.pad(t.stack([x,d]),(0,pad))
                if name=='aligned':
                    from utils import gcc_phat
                    lag=max(0,int((gcc_phat(b[:160000],a[:160000],fs=16000,interp=1)-.001)*16000))
                    a=t.nn.functional.pad(a,(lag,0))[:len(a)]
                    if hist:print('archive lag',lag)
                if name in ('prior','nodh','reset'):y=wave(m,a,b,name)
                elif name=='scratch':y=m(a*.12,b*.12)/.12
                else:y=m(a,b)
                y=y.numpy()[:n]
            assert np.isfinite(y).all() and len(y)==n,(g,i,name)
            d=d.numpy()
            if hist:
                far=slice(48000,256000);near=slice(304000,368000);dtval=nearval=''
            else:
                y.astype('f').tofile(dest/(name+'.f32'))
                s=np.load(p/'truth.npz')['s'];idx=np.arange(n)
                far=slice(12800,int(r['start']));near=slice(55200,63680)
                dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
                def snr(j):return db(s[j])-db(y[j]-s[j]) if db(s[j])>-100 else ''
                dtval=snr(dt);nearval=snr(near)
            log.writerow([g,i,name,dtval,db(d[far])-db(y[far]),nearval,db(y[near]-d[near]),abs(y).max(),sum(abs(y)>=1)])
            f.flush()
    print(name,'done',flush=True)
for name in sys.argv[5:]:
    if not name.startswith('--'):evaluate(name)
