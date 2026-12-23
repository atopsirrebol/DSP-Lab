"""Same batches, optimizer, front end and targets for all models."""
import torch, numpy as np, sys, csv
from torch import nn
from pathlib import Path
data,work=map(Path,sys.argv[1:3])
work.mkdir(exist_ok=True,parents=True)
torch.set_num_threads(3)
class Model(nn.Module):
    def __init__(self,name):
        super().__init__()
        self.name=name
        a,h={'mlp':(48,32),'gru':(32,20),'lstm':(32,16)}[name]
        self.proj=nn.Linear(101,a)
        self.cell=nn.Linear(a,h) if name=='mlp' else getattr(nn,name.upper())(a,h,batch_first=True)
        self.out=nn.Linear(h,18)
    def forward(self,x,state=None):
        x=self.proj(x).relu()
        if self.name=='mlp':x=self.cell(x).relu()
        else:x,state=self.cell(x,state)
        return self.out(x),state
with np.load(data/'full.npz') as d:
    X=torch.tensor(d['x'],dtype=torch.float32).reshape(160,750,101)
    Y=torch.tensor(d['y'],dtype=torch.float32).reshape(160,750,18)
mu=X.mean((0,1));sd=X.std((0,1)).clamp_min(.02)
X=(X-mu)/sd
test=torch.tensor(np.fromfile(data/'test/20000/examples.bin').reshape(1,-1,117)[:,:,:101],dtype=torch.float32)
with open('learning.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow(['model','params','epoch','loss'])
    for name in ('mlp','gru','lstm'):
        torch.manual_seed(71)
        rng=torch.Generator().manual_seed(37)
        net=Model(name)
        opt=torch.optim.AdamW(net.parameters(),lr=.002)
        for epoch in range(20):
            total=0
            for batch in torch.randperm(160,generator=rng).split(8):
                state=None
                for t in range(0,750,125):
                    y=Y[batch,t:t+125]
                    z,state=net(X[batch,t:t+125],state)
                    if isinstance(state,tuple):state=tuple(v.detach() for v in state)
                    elif state is not None:state=state.detach()
                    loss=nn.functional.mse_loss(z[:,:,:16].sigmoid(),y[:,:,:16])+.2*nn.functional.binary_cross_entropy_with_logits(z[:,:,16:],y[:,:,16:],pos_weight=torch.tensor([1.,5.]))
                    opt.zero_grad();loss.backward()
                    nn.utils.clip_grad_norm_(net.parameters(),5.)
                    opt.step();total+=loss.item()
            log.writerow([name,sum(p.numel() for p in net.parameters()),epoch+1,total/120]);f.flush()
            if epoch%5==4:print(name,epoch+1,total/120,flush=True)
        with torch.no_grad():
            np.save(work/(name+'.npy'),net((test-mu)/sd)[0].sigmoid()[0].numpy())
            net.proj.weight.div_(sd);net.proj.bias.sub_(net.proj.weight@mu)
            with open(name+'.txt','w') as out:
                print(name,file=out)
                for p in net.parameters():np.savetxt(out,p.numpy().reshape(-1),fmt='%.9g')