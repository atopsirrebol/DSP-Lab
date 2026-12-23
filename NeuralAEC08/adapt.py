from pathlib import Path
import sys,csv,torch as t,numpy as np,onnx
sys.path.insert(0,'../NeuralAEC07')
from train import RES
from features import features
def load(root):
    def one(i):
        with np.load(root/(str(i)+'.npz')) as a:return a['power'],a['target']
    p,s=map(np.array,zip(*(one(i) for i in range(10000,10160))))
    assert np.isfinite(p).all()
    return t.tensor(features(p)),t.tensor(p[:,:,2]),t.tensor(s)
old,new=map(load,map(Path,sys.argv[1:3]))
for name,other in [('control',old),('mix',new)]:
    t.manual_seed(808)
    m=RES();m.load_state_dict(t.load('../NeuralAEC07/res.pt',weights_only=True))
    opt=t.optim.AdamW(m.parameters(),lr=.0005)
    with open(name+'.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['epoch','loss'])
        for epoch in range(12):
            losslog=[]
            for ids in t.randperm(160).split(16):
                x,e,s=[t.cat([a[ids[:8]],b[ids[8:]]]) for a,b in zip(old,other)]
                u=m(x,t.zeros(1,16,48))[0]
                gain=(s/(e+1e-6)).sqrt().clamp_max(1)
                near=(s.mean(-1,True)>2e-4).float()
                loss=((u[:,:,:32]-gain).square()*(.1+e.sqrt().sqrt())).mean()+.08*t.nn.functional.binary_cross_entropy(u[:,:,32:],near)
                opt.zero_grad();loss.backward();t.nn.utils.clip_grad_norm_(m.parameters(),3,error_if_nonfinite=True);opt.step()
                losslog.append(loss.item())
            w.writerow([epoch+1,np.mean(losslog)]);f.flush()
    m.eval();t.save(m.state_dict(),name+'.pt')
    t.onnx.export(m,(x[:1,:1],t.zeros(1,1,48)),name+'.onnx',opset_version=17,dynamo=False,input_names=['frame','state'],output_names=['gain','next'])
    onnx.checker.check_model(name+'.onnx')
