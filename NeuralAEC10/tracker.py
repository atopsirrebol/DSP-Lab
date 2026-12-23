"""Causal delay lock and a fast, two-basis echo predictor in parallel with 09."""
import sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NeuralAEC09'))
from live import Live,N
def dot(x):return float(x@x)
def locate(x,d):
    # Pre-emphasis reduces the pitch side lobes of the speech autocorrelation.
    u=x[1:]-.9*x[:-1];v=d[1:]-.9*d[:-1]
    p=np.r_[0.,np.cumsum(u*u)]
    score=np.correlate(u,v,'valid')/np.sqrt((p[len(v):]-p[:-len(v)]).clip(0)*dot(v)+1e-12)
    s=np.abs(score[::-1]);i=int(s.argmax())
    frac=0.
    if 0<i<len(s)-1:
        a,b,c=s[i-1:i+2]
        frac=.5*(a-c)/(a-2*b+c+1e-12)
    return i+float(frac),float(s[i]),s
class Fast(Live):
    def __init__(self,detect=True,dynamic=True,drift=True,guard=True,attenuate=True,buffered=False,transfer=False):
        self.transfer=transfer
        self.buffered=buffered
        self.attenuate=attenuate
        self.detect=detect;self.dynamic=dynamic;self.drift=drift;self.guard=guard
        super().__init__()
    def reset(self):
        super().reset()
        self.history=np.zeros(768);self.delay=None;self.rate=0.
        self.coef=np.zeros(2);self.trace=[];self.points=[];self.boost=0
        self.energy=.0025;self.candidate=None;self.moves=[];self.polarity=0;self.flips=0;self.window=0;self.gains=[];self.outpos=0;self.last=1.
        self.wide=np.zeros(1024);self.lastmic=np.zeros(N)
    def output(self,y):
        if not self.attenuate:return y
        for i in range(0,len(y),N):
            target=self.gains[self.outpos];self.outpos+=1
            y[i:i+32]*=np.linspace(self.last,target,32)
            y[i+32:i+N]*=target;self.last=target
        return y
    def push(self,block):return self.output(super().push(block))
    def flush(self):return self.output(super().flush())
    def residual(self,block):
        slow=super().residual(block)
        x,d=block
        buf=np.r_[self.history,x];self.history=buf[-768:]
        lag,conf,scores=locate(buf,d);t=len(self.trace)
        wide=np.r_[self.wide,x];self.wide=wide[-1024:]
        m=np.r_[self.lastmic,d];self.lastmic=d.copy()
        change=False;dt=False;use=False;mu=0.
        ok=conf>.23 and dot(d)>1e-5 and dot(x)>1e-6
        if self.delay is not None and self.drift:
            self.delay=float(np.clip(self.delay+self.rate,0,768))
        if self.candidate is not None and t-self.candidate[0]>1:self.candidate=None
        if ok:
            if self.delay is None:
                self.delay=lag;self.boost=8
            elif abs(lag-self.delay)>8:
                old=max(scores[max(0,round(self.delay)-2):round(self.delay)+3])
                # Independent phase check over two hops to reject pitch aliases.
                cr=np.fft.rfft(m,2048)*np.fft.rfft(wide,2048).conj()
                phat=np.abs(np.fft.irfft(cr/(abs(cr)+1e-9))[(np.arange(769)-768)%2048])
                supported=abs(phat.argmax()-lag)<3 and phat.max()>.095
                if self.detect and supported and conf>old+.13 and self.candidate is not None and abs(lag-self.candidate[1])<2:
                    if self.transfer:
                        shift=int(round(lag-self.delay))
                        h=np.fft.irfft(self.front.fg)[:,:N].ravel()
                        moved=np.roll(h,shift)
                        if shift>0:moved[:shift]=0
                        elif shift<0:moved[shift:]=0
                        H=np.fft.rfft(moved.reshape(-1,N),2*N)
                        proposal=d-np.fft.irfft((self.front.X*H).sum(0))[N:]
                        if dot(proposal)<.6*dot(slow):
                            self.front.fg[:]=H;self.front.bg[:]=H
                            self.front.ef=self.front.eb=dot(proposal)/N
                            self.front.wins=self.front.bad=0
                            slow=proposal;self.moves.append(t)
                    self.delay=lag;self.rate=0.;self.points.clear()
                    self.boost=10;self.coef.fill(0);change=True
                self.candidate=(t,lag) if conf>old+.1 else None
            else:self.candidate=None
            if abs(lag-self.delay)<4:
                if self.drift:
                    self.delay+=.7*(lag-self.delay)
                    self.points.append((t,lag))
                    self.points=[q for q in self.points if q[0]>=t-62]
                    if len(self.points)>=12:
                        ts,ds=np.asarray(self.points).T
                        a=ts-ts.mean()
                        self.rate=float(np.clip((a@ds)/(a@a),-.16,.16))
                else:self.delay=round(self.delay)
        y=slow;strength=0.
        if self.delay is not None:
            u=np.interp(np.arange(N)+768-self.delay,np.arange(len(buf)),buf)
            self.energy=.94*self.energy+.06*dot(u)/N
            v=np.tanh(u/(np.sqrt(self.energy)+1e-6))*np.sqrt(self.energy)
            B=np.stack([u,v])
            gram=B@B.T;rhs=B@d
            goal=np.linalg.solve(gram+np.eye(2)*(.002*gram[0,0]+1e-7),rhs)
            fit=1-dot(d-goal@B)/(dot(d)+1e-12)
            strength=fit
            dt=dot(d)>1e-5 and (fit<.55 or conf<.2)
            if self.detect and ok and abs(lag-self.delay)>8 and conf>.35:
                trial=np.interp(np.arange(N)+768-lag,np.arange(len(buf)),buf)
                temp=d-trial*((trial@d)/(dot(trial)+1e-6))
                if dot(temp)<.55*dot(d) and dot(temp)<dot(y):
                    y=temp;use=True;strength=1-dot(temp)/(dot(d)+1e-12)
            # Sign reversal at a stationary peak can be a new path too.
            if self.buffered and self.detect and conf>.4 and fit>.62 and abs(lag-self.delay)<2:
                polarity=np.sign(rhs[0])
                self.flips=self.flips+1 if self.polarity and polarity!=self.polarity else 0
                if not self.polarity or change:self.polarity=polarity;self.flips=0
                if self.flips>=2:
                    change=True;self.polarity=polarity;self.flips=0
                    self.coef.fill(0);self.boost=10
            else:self.flips=0
            if self.boost:self.boost-=1
            if (not self.guard or not dt) and dot(u)>1e-5:
                mu=(.94 if change or self.boost else .12+.48*conf) if self.dynamic else .18
                self.coef+=mu*(goal-self.coef)
                self.coef=np.clip(self.coef,-6,6)
            e=d-self.coef@B
            if dot(e)<dot(y) and (not self.guard or fit>.18):
                y=e;use=True
        weight=np.clip((strength-.55)/.33,0,1)*np.clip((conf-.2)/.26,0,1)
        if self.buffered:
            # Only revise hops still queued by the existing synthesis delay.
            if change:
                self.window=16
                if strength>.65 and conf>.37:
                    for i in range(max(self.outpos,t-2),t):self.gains[i]=.22
            if self.window>0:
                self.window-=1
                self.gains.append(float(1-.9*weight) if ok and not dt else 1.)
            else:self.gains.append(1.)
        else:self.gains.append(float(1-.88*weight) if ok else 1.)
        self.trace.append((t,lag,conf,self.delay or 0.,self.rate*1e6/N,int(change),int(dt),mu,int(use)))
        return y
def replay(net,a):
    net.reset()
    n=a.shape[1];z=np.pad(a,((0,0),(0,max(768,((n+255)//256)*256)-n)))
    return np.concatenate([net.push(b) for b in z.reshape(2,-1,N).transpose(1,0,2)]+[net.flush()])[:n]
