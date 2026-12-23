from pathlib import Path
import csv,sys,numpy as np, torch as t, onnx
from torch import nn
from features import features
t.set_num_threads(3)
t.manual_seed(707)
class RES(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc=nn.Sequential(nn.Linear(128,64),nn.ReLU())
        self.gru=nn.GRU(64,48,batch_first=True)
        self.out=nn.Linear(48,33)
    def forward(self,x,h):
        v,h=self.gru(self.enc(x),h)
        return t.sigmoid(self.out(v)),h
if __name__=='__main__':
    data=[np.load(Path(sys.argv[1])/(str(i)+'.npz')) for i in range(10000,10160)]
    p=np.array([a['power'] for a in data])
    x=t.tensor(features(p));s=t.tensor(np.array([a['target'] for a in data]))
    e=t.tensor(p[:,:,2]);near=(s.mean(-1,True)>2e-4).float()
    gain=(s/(e+1e-6)).sqrt().clamp_max(1)
    weight=.1+e.sqrt().sqrt()
    net=RES();opt=t.optim.AdamW(net.parameters(),lr=.003)
    with open('loss.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['epoch','loss'])
        for epoch in range(30):
            losses=[]
            for ids in t.randperm(160).split(16):
                y,_=net(x[ids],t.zeros(1,len(ids),48))
                loss=(((y[:,:,:32]-gain[ids])**2)*weight[ids]).mean()+.08*nn.functional.binary_cross_entropy(y[:,:,32:],near[ids])
                opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(net.parameters(),3,error_if_nonfinite=True);opt.step()
                losses.append(loss.item())
            w.writerow([epoch+1,np.mean(losses)])
            if epoch%5==4:print(epoch+1,np.mean(losses),flush=True)
    net.eval();t.save(net.state_dict(),'res.pt')
    t.onnx.export(net,(x[:1,:1],t.zeros(1,1,48)),'res.onnx',opset_version=17,dynamo=False,
                  input_names=['frame','state'],output_names=['gain','next'])
    onnx.checker.check_model('res.onnx')
