"""256 sample constrained partitioned FDAF. Each instance processes one mono stream."""
import numpy as np
N=256
def power(x):return float(x@x/N)
class Shadow:
    def __init__(self,parts=16,dual=True,freeze=True,tail=True,variable=True,normalize=True,lagged=False,trust=False):
        self.trust=trust;self.lagged=lagged;self.normalize=normalize;self.parts=parts;self.dual=dual;self.freeze=freeze;self.variable=variable
        self.weight=(.08+np.exp(-np.arange(parts)/3.5) if tail else np.ones(parts))[:,None]
        self.fade=np.linspace(0,1,N)
        self.reset()
    def reset(self):
        self.X=np.zeros((self.parts,N+1),complex)
        self.bg=np.zeros_like(self.X);self.fg=np.zeros_like(self.X)
        self.hist=np.zeros(384)
        self.prev=np.zeros(N);self.age=self.wins=self.bad=0
        self.px=self.pd=self.cross=0.;self.ef=self.eb=0.
        self.level=.001;self.events=[]
    def push(self,block):
        x,d=np.asarray(block,float)
        if not np.isfinite(block).all():raise ValueError('nonfinite input')
        self.X[1:]=self.X[:-1].copy()
        self.X[0]=np.fft.rfft(np.r_[self.prev,x]);self.prev=x.copy()
        def estimate(h):return np.fft.irfft((self.X*h).sum(0))[N:]
        b=d-estimate(self.bg);f=d-estimate(self.fg) if self.dual else b
        px=power(x);pd=power(d)
        self.level=.96*self.level+.04*px
        D=np.fft.rfft(d,2*N)
        # Compare time-matched windows, before echo subtraction.
        if self.lagged:
            hist=np.concatenate([self.hist,x])
            A=np.fft.rfft(np.stack([hist[j:j+N] for j in (384,256,128,0)]),2*N)
            self.hist=hist[N:]
        else:A=np.fft.rfft(x,2*N)
        self.px=.90*self.px+.10*abs(A)**2
        self.pd=.90*self.pd+.10*abs(D)**2
        self.cross=.90*self.cross+.10*A.conj()*D
        coh=float((abs(self.cross)**2/(self.px*self.pd+1e-10)).clip(0,1)[...,3:130].mean(axis=-1).max())
        quiet=px<max(1e-8,.0005*self.level)
        near=self.age>12 and coh<.16 and pd>2e-6 and power(f)>.16*pd
        hold=quiet or (self.freeze and near)
        self.ef=.8*self.ef+.2*power(f);self.eb=.8*self.eb+.2*power(b)
        self.wins=self.wins+1 if self.eb<.88*self.ef and not hold else 0
        self.bad=self.bad+1 if self.eb>2*self.ef+1e-8 else 0
        event='';y=f
        if not np.isfinite(b).all() or power(b)>25*pd+.001 or (self.dual and self.bad>=3):
            self.bg[:]=self.fg;self.bad=0;self.eb=self.ef;event='rollback';hold=True
            if not self.dual:y=d
        elif self.dual and self.wins>=3:
            self.fg[:]=self.bg;y=f+(b-f)*self.fade
            self.ef=self.eb;self.wins=0;event='promote'
        mu=.75
        if self.variable:mu=.18+.72*np.clip((coh-.09)/.3,0,1)
        if not hold:
            E=np.fft.rfft(np.pad(b,(N,0)))
            denom=(self.weight*abs(self.X)**2).sum(0)+N*max(self.level*.003,1e-7)
            if not self.normalize:denom=(self.weight*abs(self.X)**2).sum(0)+N*.001*.003
            grad=np.fft.irfft(self.weight*self.X.conj()*(E/denom))
            grad[:,N:]=0
            self.bg+=mu*np.fft.rfft(grad)
        if self.trust:
            # Bound cancellation by current block evidence, with ridge damping.
            pred=d-y
            alpha=np.clip((pred@d)/(pred@pred+.005*(d@d)+1e-9),0.,1.)
            y=d-alpha*pred
        self.events.append((self.age,coh,int(hold),0 if hold else mu,event,pd,power(f),power(b),power(y)))
        self.age+=1
        return y
def run(a,**kw):
    m=Shadow(**kw)
    z=np.pad(a,((0,0),(0,(-a.shape[1])%N)))
    y=np.concatenate([m.push(b) for b in z.reshape(2,-1,N).transpose(1,0,2)])
    return y[:a.shape[1]],m
