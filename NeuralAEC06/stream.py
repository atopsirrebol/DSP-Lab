"""NumPy streaming interface. Feed two channels, one 256-sample hop per push."""
import numpy as np
import onnxruntime as ort
class Stream:
    def __init__(self,path,scale=1.):
        opt=ort.SessionOptions();opt.intra_op_num_threads=1
        self.session=ort.InferenceSession(str(path),opt,providers=['CPUExecutionProvider'])
        self.scale=scale
        self.win=(.5-.5*np.cos(2*np.pi*np.arange(1024)/1024)).astype('f')
        self.reset()
    def reset(self):
        self.buf=np.empty((2,0),'f')
        self.state=np.zeros((4,1,513,18),'f')
        self.u=np.zeros((513,4),'F')
        self.h=np.zeros_like(self.u);self.delta=self.h.copy()
        self.acc=np.zeros(1024,'f');self.den=self.acc.copy()
        self.frame=0;self.done=False
    def filter_frame(self,x,d,e):
        return e
    def _consume(self):
        out=[]
        while self.buf.shape[1]>=1024:
            x,d=np.fft.rfft(self.buf[:,:1024]*self.win).astype('F')
            mic=d
            self.u[:,:3]=self.u[:,1:].copy();self.u[:,3]=x
            if np.abs(self.u).mean()>=1e-5:
                err=d-(self.u*self.h).sum(1)
                z=np.column_stack([self.u,err,self.delta])
                a,b,self.state=self.session.run(None,dict(re=z.real.copy(),im=z.imag.copy(),state=self.state))
                old=self.h;self.h=old+(a+1j*b)*err[:,None];self.delta=self.h-old
                d=d-(self.u*self.h).sum(1)
            d=self.filter_frame(x,mic,d)
            self.acc+=np.fft.irfft(d)*self.win
            self.den+=self.win**2
            if self.frame>=2:out.append(self.acc[:256]/self.den[:256]/self.scale)
            for v in (self.acc,self.den):
                v[:-256]=v[256:];v[-256:]=0
            self.frame+=1;self.buf=self.buf[:,256:]
        return np.concatenate(out) if out else np.empty(0,'f')
    def push(self,block):
        assert not self.done and block.shape==(2,256)
        self.buf=np.concatenate([self.buf,np.asarray(block,'f')*self.scale],1)
        if not self.frame:
            if self.buf.shape[1]<768:return np.empty(0,'f')
            self.buf=np.pad(self.buf,((0,0),(512,0)),mode='reflect')
        return self._consume()
    def flush(self):
        assert self.frame and not self.done
        self.done=True
        self.buf=np.pad(self.buf,((0,0),(0,512)),mode='reflect')
        tail=self._consume()
        return np.concatenate([tail,self.acc[:256]/self.den[:256]/self.scale])
