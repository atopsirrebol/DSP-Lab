"""Offline only. Intermediate waveforms stay outside the repository."""
import sys,json,tempfile,subprocess
from pathlib import Path
import numpy as np, torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NeuralAEC16'))
from bench import F, evaluate, load_model

def prior(model,x,m):
    X,D=model.stft(torch.stack([x,m])).unbind()
    net=model.kg_net
    net.init_hidden(len(X),'cpu')
    h=X.new_zeros(len(X),4)
    dh=torch.zeros_like(h)
    out=[]
    for i,u in enumerate(torch.nn.functional.pad(X,(3,0)).unfold(1,4,1).unbind(1)):
        if u.abs().mean()<1e-5:
            out.append(torch.zeros_like(D[:,i]))
            continue
        pred=(u*h).sum(1)
        error=D[:,i]-pred
        gain=net(torch.cat((u,error[:,None],dh),1)).squeeze(-1)
        old=h
        h=h+gain*error[:,None]
        dh=h-old
        out.append(pred)
    return model.istft(D-torch.stack(out,1))

def aec(exe,x,d,mode):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'in'
        q=p.with_name('out')
        np.pad(np.column_stack([x,d]),((0,640),(0,0))).astype('<f8').tofile(p)
        subprocess.run([exe,str(p),str(q),str(mode)],check=True,timeout=40,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        return np.fromfile(q,'<f8')[128:128+len(d)]

@torch.no_grad()
def generate(cfg,dst):
    dst.mkdir(exist_ok=False)
    model=load_model(cfg['nkf'])
    records={}
    for p in Path(cfg['root']).glob('*/meta.json'):
        r,x,d,z=evaluate(p.parent,cfg)
        key=r['mode']+str(r['gain']) if r['mode']=='echo' else r['mode']
        records[key]=(x,d,z,r.get('lag',128))
    def replay(key,x,d,extra=False,**other):
        print(key,flush=True)
        data=dict(raw=d.mean(1),**other)
        ref=torch.tensor(x,dtype=torch.float32)
        for label,fn in [('nkf',model),('prior',lambda x,y:prior(model,x,y))]:
            if label=='prior' and not extra:continue
            data[label]=np.mean([fn(ref,torch.tensor(z,dtype=torch.float32)).numpy() for z in d.T],axis=0,dtype=float)
        for label,mode in [('aec3',0),('unity',1),('quarter',6)]:
            if extra or not mode:
                data[label]=np.mean([aec(cfg['exe'],x,z,mode) for z in d.T],axis=0)
        assert all(v.shape==x.shape and np.isfinite(v).all() for v in data.values())
        np.savez(dst/(key+'.npz'),**data)
    x,d,_,_=records['echo6']
    near=records['near'][1]
    j=slice(3*F,9*F)
    for key in ['near','double','echo6','echo0','echo3','ambient']:
        ref,m,z,lag=records[key]
        if key=='double':assert np.array_equal(x,ref)
        replay(key,ref,m,key in ('double','echo6'),xmos=z,aligned=np.roll(z,128-lag-872))
    for ser in (0,-6,6,18):
        s=near*np.sqrt(np.mean(d[j]**2)/np.mean(near[j]**2))*10**(ser/20)
        replay('s'+str(ser),x,d+s,True,voice=s.mean(1),echo=d.mean(1))
if __name__=='__main__':
    generate(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')),Path(sys.argv[2]))
