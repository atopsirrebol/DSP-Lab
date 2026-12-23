from pathlib import Path
import numpy as np, torch as t, sys, csv, hashlib
src=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(src))
from nkf import NKF
root=Path(sys.argv[2])
t.set_num_threads(1)
def get(name):
    m=NKF()
    p=src/'nkf_epoch70.pt' if name=='official' else Path(name+'.pt')
    if name=='official':
        assert hashlib.sha256(p.read_bytes()).hexdigest()=='850ac29d41870b3256f0ef5d9651a3b9ceef8f475d475bd4cbaf79ff7273c231'
    m.load_state_dict(t.load(p,map_location='cpu',weights_only=True))
    return m.eval()
def pair(p):
    return t.tensor(np.fromfile(p/'pair.bin').reshape(-1,2).T,dtype=t.float32)
def step_loop(net,x,d,mode='',noise=0.):
    n,T=x.shape
    net.init_hidden(n,'cpu')
    if noise:
        for h in (net.h_rr,net.h_ir,net.h_ri,net.h_ii):h.normal_(std=noise)
    h=x.new_zeros(n,4);delta=t.zeros_like(h)
    if noise:h.normal_(std=noise);delta.normal_(std=noise)
    windows=t.nn.functional.pad(x,(3,0)).unfold(1,4,1)
    out=[]
    for j,u in enumerate(windows.unbind(1)):
        if u.abs().mean()<1e-5:
            out.append(t.zeros_like(d[:,j]));continue
        if mode=='reset':net.init_hidden(n,'cpu')
        pred=(u*h).sum(1)
        err=d[:,j]-pred
        z=t.cat([u,err[:,None],delta if mode!='nodh' else delta*0],1)
        gain=net(z).squeeze(-1)
        old=h
        h=h+gain*err[:,None]
        delta=h-old
        out.append(pred if mode=='prior' else (u*h).sum(1))
    return t.stack(out,1)
def wave(m,x,d,mode=''):
    X,D=m.stft(t.stack([x,d])).unbind()
    return m.istft(D-step_loop(m.kg_net,X,D,mode))
