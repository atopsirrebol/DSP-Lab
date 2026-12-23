import torch as T
from torch import nn
import torch.nn.functional as F
import numpy as np
T.set_num_threads(3)
H=128
win=T.sin(T.pi*(T.arange(256)+.5)/256)
def features(pair,e):
    x=T.tensor(np.column_stack((pair,e)).T.copy(),dtype=T.float32)
    z=T.fft.rfft(F.pad(x,(H,H)).unfold(-1,256,H)*win).transpose(0,1)
    u=z/(z.abs()+1e-5).sqrt()
    return T.cat((u.real,u.imag),1),z[:,2]
def ola(z):
    v=T.fft.irfft(z)*win
    return (v[...,1:,:H]+v[...,:-1,H:]).flatten(-2)
class Mask(nn.Module):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
        self.enc=nn.Conv1d(6,8,5,4,2)
        self.proj=nn.Linear(264,40)
        self.gru=nn.GRU(40,40,batch_first=True)
        self.head=nn.Linear(40,258)
    def forward(self,x,h):
        b,t=x.shape[:2]
        x=x.reshape(-1,6,129)
        if self.kind=='tied':
            # complex multiplication using a real block matrix
            r,i=self.enc.weight[:4].chunk(2,1)
            w=T.cat([T.cat([r,-i],1),T.cat([i,r],1)],0)
            x=F.conv1d(x,w,self.enc.bias,stride=4,padding=2)
        else:x=self.enc(x)
        x=self.proj(F.leaky_relu(x,.1).reshape(b,t,264)).relu()
        y,h=self.gru(x,h)
        a,c=self.head(y).chunk(2,-1)
        return 1.25*T.sigmoid(a),(.5*T.tanh(c) if self.kind!='real' else T.zeros_like(c)),h
def losses(y,s):
    # RMS floors keep single-talk or nearly silent crops finite.
    scale=(s.square().mean(1)+.0001).sqrt()
    wave=((y-s).abs().mean(1)/scale).mean()
    mag=0
    for n in (128,512):
        def spec(v):return T.fft.rfft(v.unfold(1,n,n//2)*T.hann_window(n)).abs()
        mag+=((spec(y)-spec(s)).abs().mean((1,2))/(scale*n**.5)).mean()/2
    a=y-y.mean(1,True);b=s-s.mean(1,True)
    p=b*((a*b).sum(1,True)/(b.square().sum(1,True)+1e-8))
    si=-10*T.log10((p.square().sum(1)+1e-7)/((a-p).square().sum(1)+1e-7))
    active=(s.square().mean(1)>1e-6).float()
    return wave+.5*mag+.008*(si*active).sum()/active.sum().clamp_min(1)