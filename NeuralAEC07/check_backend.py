from cascade import *
from train import RES
import torch as t,csv
root,models,src=map(Path,sys.argv[1:4])
sys.path.insert(0,str(src.resolve()))
from nkf import NKF
t.set_num_threads(1)
class TorchGain:
    def __init__(self):
        m=NKF();m.load_state_dict(t.load(src/'nkf_epoch70.pt',map_location='cpu',weights_only=True));self.net=m.eval().kg_net
    def run(self,_,inputs):
        m=self.net
        m.h_rr,m.h_ir,m.h_ri,m.h_ii=t.tensor(inputs['state']).unbind()
        y=m(t.complex(t.tensor(inputs['re']),t.tensor(inputs['im']))).squeeze(-1)
        return y.real.numpy(),y.imag.numpy(),t.stack([m.h_rr,m.h_ir,m.h_ri,m.h_ii]).numpy()
class TorchRES:
    def __init__(self):
        self.m=RES();self.m.load_state_dict(t.load('res.pt',weights_only=True));self.m.eval()
    def run(self,_,inputs):
        y,h=self.m(t.tensor(inputs['frame']),t.tensor(inputs['state']))
        return y.numpy(),h.numpy()
with t.no_grad(),open('backend.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow('seed guard peak_error rms_error onnx_resets torch_resets'.split())
    st=Cascade(models/'official.onnx','res.onnx')
    alt=Cascade(models/'official.onnx','res.onnx');alt.session=TorchGain();alt.res=TorchRES()
    with open('parity.csv') as srcfile:
        for r in csv.DictReader(srcfile):
            if float(r['max_wave_error'])<1e-4:continue
            a=np.fromfile(root/r['group']/r['seed']/'pair.bin').reshape(-1,2)[:96000].T
            for flag in [False,True]:
                st.guard=alt.guard=flag
                delta=replay(st,a)-replay(alt,a)
                log.writerow([r['seed'],flag,abs(delta).max(),np.sqrt(np.mean(delta**2)),len(st.trips),len(alt.trips)])
