from core import *
from stream import Stream
import time,onnx
class Cell(t.nn.Module):
    def __init__(self,kg):
        super().__init__();self.k=kg
    def forward(self,re,im,state):
        k=self.k
        def dense(layer,a,b):return layer.linear_real(a),layer.linear_imag(b)
        def block(seq,a,b):
            u,v=dense(seq[0],a,b)
            return seq[1].prelu(u),seq[1].prelu(v)
        a,b=block(k.fc_in,re,im)
        r,i=k.complex_gru.gru_r,k.complex_gru.gru_i
        rr,h0=r(a[:,None],state[0]);ir,h1=r(b[:,None],state[1])
        ri,h2=i(a[:,None],state[2]);ii,h3=i(b[:,None],state[3])
        u,v=block(k.fc_out,(rr-ii)[:,0],(ri+ir)[:,0])
        x,y=dense(k.fc_out[2],u,v)
        return x,y,t.stack([h0,h1,h2,h3])
@t.no_grad()
def test(name,w):
    m=get(name)
    path=Path(sys.argv[3])/(name+'.onnx')
    path.parent.mkdir(parents=True,exist_ok=True)
    args=(t.zeros(513,9),t.zeros(513,9),t.zeros(4,1,513,18))
    t.onnx.export(Cell(m.kg_net).eval(),args,path,input_names=['re','im','state'],output_names=['kr','ki','next'],opset_version=17,dynamo=False)
    onnx.checker.check_model(str(path))
    scale=.12 if name=='scratch' else 1.
    st=Stream(path,scale)
    for g,i in [('test','20000'),('stress','30009')]:
        x=pair(root/g/i)[:,:96000]
        ref=m(*(x*scale))/scale
        alt=wave(m,*(x*scale))/scale
        st.reset();out=[];times=[]
        for block in x.numpy().reshape(2,-1,256).transpose(1,0,2):
            start=time.perf_counter_ns()
            out.append(st.push(block))
            times.append((time.perf_counter_ns()-start)/1000)
        out.append(st.flush());y=np.concatenate(out)
        err=np.abs(ref.numpy()-y)
        row=[name,i,float((ref-alt).abs().max()),err.max(),np.sqrt(np.mean(err**2)),np.median(times[10:]),np.percentile(times[10:],95),np.mean(times[10:])/16000]
        print(row,flush=True);w.writerow(row)
        assert len(y)==96000 and np.isfinite(err).all() and err.max()<.001
for name in sys.argv[4:]:
    with open(name+'_stream.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('model id loop_max onnx_max onnx_rms median_us p95_us rtf'.split())
        test(name,w)
