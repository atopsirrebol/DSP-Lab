import torch as t, numpy as np, csv, sys
from pathlib import Path
from torch import nn
t.set_num_threads(2)
t.manual_seed(105)
win=t.hann_window(512)
def rows(groups):
    with open('../NeuralAEC01/manifest.csv') as f:
        return [r for r in csv.DictReader(f) if r['group'] in groups]
def folder(r):return Path(sys.argv[1])/r['group']/r['seed']
def data(rs):
    def load(r):
        p=folder(r)
        x,d=np.fromfile(p/'pair.bin')[:192000].reshape(-1,2).T
        return np.stack([x,d,np.load(p/'truth.npz')['e']])
    v=t.tensor(np.stack(list(map(load,rs))),dtype=t.float)
    z=t.stft(v.flatten(0,1),512,256,window=win,return_complex=True,pad_mode='constant')
    return z.reshape(len(rs),3,257,-1).permute(3,0,2,1).contiguous()
def model():return nn.Sequential(nn.Linear(4,8),nn.Tanh(),nn.Linear(8,1),nn.Sigmoid())
def run(z,net):
    u=z.new_zeros((*z.shape[1:3],8))
    h=t.zeros_like(u);p=t.ones_like(u.real)*.1
    r=.001;out=[]
    for frame in z:
        x,d,_=frame.unbind(-1)
        u=t.cat([x[...,None],u[...,:-1]],-1)
        y=(u*h).sum(-1)
        e=d-y
        out.append(y)
        r=.85*r+.15*e.detach().abs().square()
        p=(p+.0005).clamp_max(.3)
        v=(p*u.abs().square()).sum(-1)
        k=p*u.conj()/(v+r+.0001)[...,None]
        if net is not None:
            f=t.stack([v,r,y.detach().abs().square(),e.detach().abs().square()],-1)
            k=k*net(t.log(f+.0001)*.25)
        h=h+k*e[...,None]
        p=p*(1-(k.detach()*u).real)
        if len(out)%48==0:h=h.detach()
    return t.stack(out)
if __name__=='__main__':
    z=data(rows(['full']))
    net=model();opt=t.optim.Adam(net.parameters(),lr=.015)
    with open('loss.csv','w') as log:
        print('epoch,loss',file=log)
        for epoch in range(8):
            losses=[]
            for ids in t.randperm(len(z[0])).split(16):
                a=int(t.randint(0,249,()))
                q=z[a:a+128,ids,::4]
                target=q[...,2]
                loss=((run(q,net)-target).abs().mean((0,2))/(target.abs().mean((0,2))+.001)).mean()
                assert t.isfinite(loss);opt.zero_grad();loss.backward();opt.step();losses.append(loss.item())
            print(epoch,np.mean(losses),flush=True)
            print(epoch,np.mean(losses),sep=',',file=log)
            t.save(net.state_dict(),'gate.pt')

