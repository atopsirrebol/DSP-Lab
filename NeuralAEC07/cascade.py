from pathlib import Path
import sys,numpy as np,onnxruntime as ort
sys.path.insert(1,str(Path(__file__).resolve().parents[1]/'NeuralAEC06'))
from stream import Stream
from features import bands,features

def limit(y):
    a=np.abs(y)
    return np.sign(y)*np.where(a<=.94,a,.94+.05*np.tanh((a-.94)/.05))

class Cascade(Stream):
    def __init__(self,nkf,res,scale=1.,guard=True,protect=True,record=False,ratio=6.):
        self.ratio=ratio;self.guard=guard;self.protect=protect;self.record=record
        opt=ort.SessionOptions();opt.intra_op_num_threads=1
        self.res=ort.InferenceSession(str(res),opt,providers=['CPUExecutionProvider'])
        super().__init__(nkf,scale)
    def reset(self):
        super().reset()
        self.r=np.zeros((1,1,48),'f')
        self.trips=[];self.trace=[];self.over=0;self.peak=0.
    def filter_frame(self,x,d,e):
        if self.guard and (not np.isfinite(e).all() or not np.isfinite(self.state).all()
                or not np.isfinite(self.h).all() or np.vdot(e,e).real>self.ratio*np.vdot(d,d).real+.01*self.scale**2
                or np.max(abs(np.fft.irfft(e)))>.96*self.scale):
            self.trips.append(self.frame)
            self.h.fill(0);self.delta.fill(0);self.state.fill(0);self.r.fill(0)
            e=d
        z=features(bands(x/self.scale,d/self.scale,e/self.scale))
        v,self.r=self.res.run(None,dict(frame=z[None,None],state=self.r))
        v=v[0,0]
        if not np.isfinite(v).all() or not np.isfinite(self.r).all():
            self.r.fill(0);v=np.ones(33,'f')
        g=v[:32]
        safe=g+.75*v[-1]**2*(1-g)
        def apply(a):return e*np.r_[np.repeat(a,16),a[-1]]
        if self.record:self.trace.append((z,v,e/self.scale,apply(g)/self.scale))
        return apply(safe if self.protect else g)
    def finish(self,y):
        if len(y):
            self.over+=int(np.sum(abs(y)>=1))
            self.peak=max(self.peak,float(abs(y).max()))
        return limit(y) if self.guard else y
    def push(self,block):
        if not np.isfinite(block).all():raise ValueError('Nonfinite PCM')
        return self.finish(super().push(block))
    def flush(self):return self.finish(super().flush())

def blocks(a):
    return np.pad(a,((0,0),(0,max(768,((a.shape[1]+255)//256)*256)-a.shape[1]))).reshape(2,-1,256).transpose(1,0,2)
def replay(st,a):
    st.reset()
    return np.concatenate([st.push(b) for b in blocks(a)]+[st.flush()])[:a.shape[1]]
def ola(spec,win,n):
    y=np.zeros(len(spec)*256+768,'f');w=np.zeros_like(y)
    for j,v in enumerate(np.fft.irfft(spec)):
        i=j*256;y[i:i+1024]+=v*win;w[i:i+1024]+=win**2
    return (y[512:-512]/w[512:-512])[:n]
