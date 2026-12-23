"""16 kHz, time-major blocks. Angles positive towards increasing physical channel index."""
import itertools,time
from pathlib import Path
import numpy as np
from numpy.fft import rfft,irfft
F,H=16000,256
POS=(np.arange(4)-1.5)*.033
ANGLES=np.arange(-80,81,2)
I,J=np.array(list(itertools.combinations(range(4),2))).T
B=np.arange(10,146) # 312.5-4531.25 Hz
DELTA=np.sin(np.deg2rad(ANGLES))[:,None]*(POS[J]-POS[I])*F/343
STEER=np.exp(2j*np.pi*DELTA[:,:,None]*B/512)
def db(x):return float(10*np.log10(np.mean(np.square(x,dtype=float))+1e-16))

class Joint:
    """SIMO partitioned NLMS. Independent acoustic paths, shared gate and reference spectra."""
    def __init__(self,variant='final'):
        self.variant=variant
        self.h=np.zeros((4,24,257),complex)
        self.X=np.zeros((24,257),complex)
        self.old=np.zeros(H)
        self.floor=None
        self.t=0
        base=np.exp(-np.arange(12)/2.5)
        self.weights=np.r_[base,base*.65][:,None]
        if variant=="initial":self.weights=np.r_[np.ones(12),np.zeros(12)][:,None]
    def push(self,x,d):
        first=self.variant=="initial"
        self.X[1:12]=self.X[:11].copy()
        self.X[13:]=self.X[12:-1].copy()
        full=np.r_[self.old,x]
        self.X[12]=rfft(.08*np.tanh(full/.08)-.7*full)
        self.X[0]=rfft(full);self.old=x.copy()
        pred=irfft((self.h*self.X).sum(1))[:,H:].T
        e=d-pred
        energy=np.mean(e**2,axis=0)
        bad=energy>4*np.mean(d*d,axis=0)+1e-9
        if bad.any():
            if first:self.h[bad]=0
            e[:,bad]=d[:,bad]
        ratio=float(np.median(np.mean(e**2,axis=0)/(np.mean(d*d,axis=0)+1e-12)))
        active=np.mean(x*x)>(1e-9 if first else 2e-6)
        guard=not active or (self.floor is not None and self.t>45 and ratio>(min(.28,max(.10,4*self.floor)) if self.variant=="final" else max(.18,4*self.floor)))
        if active:
            self.t+=1
            if not guard or self.variant!="final":self.floor=ratio if self.floor is None else min(ratio,.985*self.floor+.015*ratio)
        mu=((.012 if first else 0.) if guard else (.62 if first else .65)) if active else 0.
        if mu:
            E=rfft(np.pad(e.T,((0,0),(H,0))))
            den=(self.weights*abs(self.X)**2).sum(0)+(1e-5 if first else .006)
            g=irfft(self.weights*self.X.conj()[None,:,:]*(E/den)[:,None,:])
            g[:,:,H:]=0
            self.h+=mu*rfft(g)
        return e,mu

class Spatial:
    def __init__(self):
        self.old=np.zeros((H,4));self.scores=np.zeros(len(ANGLES))
        self.theta=0.
    def scan(self,e):
        z=rfft(np.vstack([self.old,e])*np.hanning(512)[:,None],axis=0)[B].T
        self.old=e.copy()
        c=z[I]*z[J].conj()
        raw=(STEER*(c/(abs(c)+1e-10))).real.mean((1,2))
        self.scores=.72*self.scores+.28*raw
        valid=db(e)>-68 and self.scores.max()>.12
        if valid:self.theta=float(ANGLES[self.scores.argmax()])
        return self.theta,valid,self.scores.copy()

class Beam:
    def __init__(self):self.tail=np.zeros((12,4));self.last=0.
    def push(self,m,angle):
        a=np.vstack([self.tail,m]);self.tail=a[-12:].copy()
        # 4 samples base delay; interpolate between beams during steering.
        def steer(theta):
            t=np.arange(H)+8
            return sum(np.interp(t-d,np.arange(len(a)),a[:,j])
                       for j,d in enumerate(POS*np.sin(np.deg2rad(theta))*F/343))/4
        y=steer(angle)
        if angle!=self.last:
            ramp=np.linspace(0,1,32)
            y[:32]=ramp*y[:32]+(1-ramp)*steer(self.last)[:32]
        self.last=angle
        return y

class Neural:
    def __init__(self):
        import onnxruntime as ort
        opt=ort.SessionOptions();opt.intra_op_num_threads=1
        self.net=ort.InferenceSession(str(Path(__file__).resolve().parents[1]/'NeuralAEC07/res.onnx'),opt,providers=['CPUExecutionProvider'])
        self.state=np.zeros((1,1,48),'f')
        self.buf=np.zeros((3,1024))
        self.w=np.r_[.5-.5*np.cos(np.pi*np.arange(768)/768),np.ones(256)]
        self.rms=.0036
    def push(self,x,d,e):
        self.buf[:,:768]=self.buf[:,256:].copy();self.buf[:,768:]=[x,d,e]
        z=rfft(self.buf*self.w)
        p=(abs(np.vstack([z,z[1]-z[2]])[:,:512])**2).reshape(4,32,16).mean(2)
        self.rms=.92*self.rms+.08*p[0].mean()/sum(self.w**2)
        a=np.clip(.06/np.sqrt(self.rms+1e-8),.25,2)
        features=(.25*np.log10(p*a*a+1e-6)).astype('f').reshape(1,1,128)
        g,self.state=self.net.run(None,dict(frame=features,state=self.state))
        g=g.ravel();gain=g[:32]+.75*g[32]**2*(1-g[:32])
        y=irfft(z[2]*np.r_[np.repeat(gain,16),gain[-1]])[-H:]
        return np.clip(y,-.99,.99)

class Engine:
    def __init__(self,variant="final"):
        self.aec=Joint(variant);self.loc=Spatial();self.raw=Beam();self.res=Beam();self.net=Neural()
    def push(self,x,d):
        start=time.perf_counter()
        if d.shape!=(H,4) or not np.isfinite(d).all() or not np.isfinite(x).all():raise ValueError('bad input')
        e,mu=self.aec.push(x,d)
        angle,valid,scores=self.loc.scan(e)
        beam=self.res.push(e,angle)
        y=self.net.push(x,self.raw.push(d,angle),beam)
        if not np.isfinite(y).all():raise RuntimeError('nonfinite')
        row=dict(angle=angle,valid=bool(valid),mu=mu,mics=[round(db(m),1) for m in d.T],
                 levels=[round(db(m),1) for m in [x,d[:,0],e[:,0],beam,y]],
                 scan=np.round(scores,3).tolist())
        row['ms']=round(1000*(time.perf_counter()-start),3)
        return e,beam,y,row
