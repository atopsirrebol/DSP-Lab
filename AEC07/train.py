import numpy as np,torch,sys
from pathlib import Path
from torch import nn
torch.manual_seed(71);torch.set_num_threads(3)
root=Path(sys.argv[1]);d=np.load(root/'train.npz')
x=torch.tensor(d['x'],dtype=torch.float32);y=torch.tensor(d['y'],dtype=torch.float32)
mu=x.mean(0);std=x.std(0).clamp_min(.02);x=(x-mu)/std
net=nn.Sequential(nn.Linear(101,48),nn.ReLU(),nn.Linear(48,32),nn.ReLU(),nn.Linear(32,18))
opt=torch.optim.AdamW(net.parameters(),lr=.002)
for epoch in range(20):
    for j in torch.randperm(len(x)).split(512):
        z=net(x[j])
        loss=nn.functional.mse_loss(z[:,:16].sigmoid(),y[j,:16])+ .2*nn.functional.binary_cross_entropy_with_logits(z[:,16:],y[j,16:],pos_weight=torch.tensor([1.,5.]))
        opt.zero_grad();loss.backward();opt.step()
    if epoch%5==4:print(epoch+1,float(loss.detach()),flush=True)
with torch.no_grad():
    val=torch.tensor(np.load(root/'test.npz')['x'][:750],dtype=torch.float32)
    np.save(root/'expected.npy',net((val-mu)/std).sigmoid().numpy())
    net[0].weight.div_(std)
    net[0].bias.sub_(net[0].weight@mu)
    with open('weights.txt','w') as f:
        for p in net.parameters():np.savetxt(f,p.numpy().reshape(-1,1),fmt='%.9g')
