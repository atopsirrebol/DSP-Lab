from gain import *
import subprocess as sp
sys.path.insert(0,'../NeuralAEC01')
from mix import rir,conv,normalize
out=Path(sys.argv[2]).resolve()
out.mkdir(exist_ok=True,parents=True)
net=model();net.load_state_dict(t.load('gate.pt',weights_only=True))
N=96000
@t.no_grad()
def filters(rs):
    z=data(rs)
    for name,m in [('KF',None),('half',lambda f:.5),('NKF',net)]:
        y=t.istft((z[...,1]-run(z,m)).permute(1,2,0),512,256,window=win,length=N)
        assert t.isfinite(y).all()
        yield name,y.numpy()
def db(a):return 10*np.log10(np.mean(a.astype(float)**2)+1e-20)
def write(group,i,name,d,y,s,windows):
    assert len(y)==N and np.isfinite(y).all()
    log.writerow([group,i,name,*[round(db((d if tag=='far' else s)[j])-db((y if tag=='far' else y-s)[j]),5) for tag,j in windows]])
def original():
    rs=rows(['test','stress'])
    for j in range(0,80,10):
        batch=rs[j:j+10];pred=dict(filters(batch))
        for b,r in enumerate(batch):
            p=folder(r);g=r['group'];i=r['seed']
            d=np.fromfile(p/'pair.bin').reshape(-1,2)[:N,1]
            s=np.load(p/'truth.npz')['s']
            n=np.arange(N);start=int(r['start'])
            dt=(n>=start)&(n<int(r['stop']))&((n<48000)|(n>=65600))
            ys={k:v[b] for k,v in pred.items()}
            ys['MDF']=np.fromfile(p/'mdf3.bin')[:N]
            for k in ['aec3','full','complex']:
                ys[k]=np.fromfile(Path(sys.argv[3])/g/i/(k+'.f32'),dtype='f')
            for k,y in ys.items():
                write(g,i,k,d,y,s,[('dt',dt),('far',slice(12800,start))])
def trials():
    for drive in [0,1.8]:
        for switch in [0,1]:
            group=f'd{drive}_jump{switch}'
            batch=[]
            for r in rows(['test'])[:12]:
                i=r['seed'];rng=np.random.default_rng(int(i)+555)
                x=np.fromfile(folder(r)/'pair.bin').reshape(-1,2)[:N,0].copy()
                x[48000:64000]=x[8000:24000]
                z=normalize(np.tanh(drive*normalize(x)) if drive else x)
                def path(delay):return .032*np.roll(conv(z,rir(rng,.25,.2)),delay)
                d=path(64);other=path(240)
                d[:64]=0
                if switch:d[48000:]=other[48000:]
                p=out/group/i;p.mkdir(parents=True,exist_ok=True)
                np.pad(np.column_stack([x,d]),((0,640),(0,0))).tofile(p/'pair.bin')
                np.savez(p/'truth.npz',e=d)
                sp.run([sys.argv[4],p,'../NeuralAEC01/full.txt'],check=True,stdout=sp.DEVNULL)
                sp.run([sys.argv[5],p/'pair.bin',p/'aec.bin']+(['0'] if '--lab' in sys.argv else []),check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                batch.append(dict(group=str(out/group),seed=i))
            pred=dict(filters(batch))
            for b,r in enumerate(batch):
                p=folder(r);d=np.load(p/'truth.npz')['e']
                ys={k:v[b] for k,v in pred.items()}
                for k,file,delay in [('MDF','mdf3',0),('full','net',128),('aec3','aec',128)]:
                    ys[k]=np.fromfile(p/(file+'.bin'))[delay:delay+N]
                for k,y in ys.items():
                    write(group,r['seed'],k,d,y,None,[('far',slice(j,j+4000)) for j in range(32000,80000,4000)])
with open('scores.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow(['group','id','method','dt','far']);original()
with open('steps.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow(['group','id','method',*np.arange(-1,2,.25)]);trials()
