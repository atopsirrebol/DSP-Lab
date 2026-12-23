from model import *
import csv,sys,subprocess as sp
from pathlib import Path
root,work,runner=map(Path,sys.argv[1:4])
work.mkdir(exist_ok=True,parents=True)
nets={}
for kind in ('real','complex','tied'):
    net=Mask(kind);net.load_state_dict(T.load(kind+'.pt',weights_only=True));nets[kind]=net.eval()
def level(a):return 10*np.log10(np.mean(a.astype(float)**2)+1e-20)
def sisdr(y,s):
    y=y-y.mean();s=s-s.mean()
    p=s*((s*y).sum()/((s*s).sum()+1e-15))
    return level(p)-level(y-p)
@T.no_grad()
def run(r):
    group,seed=r['group'],r['seed']
    p=root/group/seed
    dst=work/group/seed;dst.mkdir(exist_ok=True,parents=True)
    archive=group=='compare'
    n=770990 if archive else 96000
    pair=np.fromfile(p/'pair.bin').reshape(-1,2)
    d=pair[:n,1]
    end=(n+127)//128*128
    raw=np.fromfile(p/'mdf3.bin')[:end]
    x,e=features(pair[:end],raw)
    assert np.max(np.abs(ola(e).numpy()-raw))<2e-6
    if archive:
        far=slice(48000,256000);near=slice(304000,368000)
    else:
        s=np.load(p/'truth.npz')['s']
        idx=np.arange(n)
        far=slice(12800,int(r['start']));near=slice(55200,63680)
        dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
    np.pad(pair[:n],((0,640-n%640),(0,0))).tofile(dst/'pair.bin')
    sp.run([runner,dst/'pair.bin',dst/'aec.bin']+(['0'] if '--lab' in sys.argv else []),
           check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    outs={'aec3':np.fromfile(dst/'aec.bin')[128:128+n],
          'full':np.fromfile(p/'full_net.bin')[128:128+n]}
    for kind,net in nets.items():
        a,b,_=net(x[None],T.zeros(1,1,40))
        mask=T.complex(a[0],b[0])
        outs[kind]=ola(e*mask).numpy()[:n]
        if kind!='real':
            outs[kind+'_mag']=ola(e*mask.abs()).numpy()[:n]
            outs[kind+'_real']=ola(e*a[0]).numpy()[:n]
        if not archive:
            np.save(dst/(kind+'.npy'),mask.numpy())
    for k,y in outs.items():
        assert len(y)==n and np.isfinite(y).all()
        y.astype('float32').tofile(dst/(k+'.f32'))
        def snr(j):return level(s[j])-level(y[j]-s[j]) if level(s[j])>-100 else ''
        vals=['','',''] if archive else [snr(dt),sisdr(y[dt],s[dt]),snr(near)]
        vals.extend([level(d[far])-level(y[far]),level(y[near]-d[near])])
        yield [group,seed,r['ser'],k,*[round(v,5) if v!='' else '' for v in vals],int(sum(abs(y)>=1))]
with open('../NeuralAEC01/manifest.csv') as f:
    cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
if '--archive' in sys.argv:cases.append(dict(group='compare',seed='0',ser=''))
with open('metrics.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group seed ser model dt_snr dt_sisdr near_snr far_db diff_dbfs over'.split())
    for r in cases:w.writerows(run(r));f.flush()