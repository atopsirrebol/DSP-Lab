"""AEC07 topology, optimizer and loss. Reset initialization for each paired run."""
from pathlib import Path
import numpy as np,torch,sys,csv
from torch import nn
root=Path(sys.argv[1])
torch.set_num_threads(3)
names=sys.argv[2:] or ['full','plain','balanced']
with open('learning.csv','a' if names==['balanced'] else 'w',newline='') as f:
    w=csv.writer(f)
    if not f.tell():w.writerow(['model','epoch','loss'])
    for name in names:
        torch.manual_seed(71)
        with np.load(root/(name+'.npz')) as data:
            x=torch.tensor(data['x'],dtype=torch.float32);y=torch.tensor(data['y'],dtype=torch.float32)
        mu=x.mean(0);std=x.std(0).clamp_min(.02);x=(x-mu)/std
        net=nn.Sequential(nn.Linear(101,48),nn.ReLU(),nn.Linear(48,32),nn.ReLU(),nn.Linear(32,18))
        opt=torch.optim.AdamW(net.parameters(),lr=.002)
        for epoch in range(20):
            total=0
            for j in torch.randperm(len(x)).split(512):
                z=net(x[j])
                loss=nn.functional.mse_loss(z[:,:16].sigmoid(),y[j,:16])+.2*nn.functional.binary_cross_entropy_with_logits(z[:,16:],y[j,16:],pos_weight=torch.tensor([1.,5.]))
                opt.zero_grad();loss.backward();opt.step()
                total+=loss.detach().item()*len(j)
            w.writerow([name,epoch+1,total/len(x)])
        with torch.no_grad():
            a=np.fromfile(root/'test'/'20000'/'examples.bin').reshape(-1,117)[:,:101]
            np.save(root/(name+'_ref.npy'),net((torch.tensor(a,dtype=torch.float32)-mu)/std).sigmoid().numpy())
            net[0].weight.div_(std);net[0].bias.sub_(net[0].weight@mu)
            with open(name+'.txt','w') as out:
                for v in net.parameters():np.savetxt(out,v.numpy().reshape(-1,1),fmt='%.9g')
        print(name,total/len(x),flush=True)
