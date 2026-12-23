"""Streaming fixed FIR + optional neural postfilter. Calibrate before playback."""
import numpy as np,onnxruntime as ort
from recover import limit
from features import bands,features
class Calibrated:
    def __init__(self,h,path,preserve=False):
        self.preserve=preserve
        self.h=np.ravel(h)
        opt=ort.SessionOptions();opt.intra_op_num_threads=1
        self.net=ort.InferenceSession(str(path),opt,providers=['CPUExecutionProvider'])
        self.win=np.hanning(1025)[:-1].astype('f');self.reset()
    def reset(self):
        self.mem=np.zeros(len(self.h)-1)
        self.r=np.zeros((1,1,48),'f')
        self.buf=np.empty((3,0),'f');self.frame=0
        self.acc=np.zeros(1024,'f');self.den=self.acc.copy()
        self.done=False;self.hold=0
    def feature(self,x,d,e):
        return features(bands(x,d,e))
    def consume(self):
        ys=[]
        while self.buf.shape[1]>=1024:
            x,d,e=np.fft.rfft(self.buf[:,:1024]*self.win).astype('F')
            v,self.r=self.net.run(None,dict(frame=self.feature(x,d,e)[None,None],state=self.r))
            u=v[0,0];g=u[:32]+.75*u[-1]**2*(1-u[:32])
            if self.preserve:
                if np.vdot(e,e).real>.0025*np.vdot(d,d).real+.01:self.hold=6
                if self.hold:
                    g=np.ones_like(g);self.hold-=1
            self.acc+=np.fft.irfft(e*np.pad(g.repeat(16),(0,1),mode='edge'))*self.win
            self.den+=self.win**2
            if self.frame>=2:ys.append(limit(self.acc[:256]/self.den[:256]))
            for a in (self.acc,self.den):
                a[:-256]=a[256:];a[-256:]=0
            self.buf=self.buf[:,256:];self.frame+=1
        return np.concatenate(ys) if ys else np.empty(0,'f')
    def push(self,block):
        assert not self.done and block.shape==(2,256) and np.isfinite(block).all()
        return self.spectral(block,self.residual(block))
    def residual(self,block):
        x,d=block
        z=np.r_[self.mem,x];self.mem=z[256:]
        return d-np.convolve(z,self.h,mode='valid')
    def spectral(self,block,e):
        x,d=block
        self.buf=np.column_stack([self.buf,np.stack([x,d,e]).astype('f')])
        if self.frame==0:
            if self.buf.shape[1]<768:return np.empty(0,'f')
            self.buf=np.pad(self.buf,((0,0),(512,0)),mode='reflect')
        return self.consume()
    def flush(self):
        assert self.frame and not self.done
        self.done=True;self.buf=np.pad(self.buf,((0,0),(0,512)),mode='reflect')
        tail=self.consume()
        return np.r_[tail,limit(self.acc[:256]/self.den[:256])]
