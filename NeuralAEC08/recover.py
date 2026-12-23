from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NeuralAEC07'))
from cascade import Cascade,replay,limit,blocks
class Recovery(Cascade):
    def reset(self):
        super().reset()
        self.streak=0;self.ramp=0;self.soft=0
    def filter_frame(self,x,d,e):
        hard=(not np.isfinite(e).all() or not np.isfinite(self.h).all()
              or not np.isfinite(self.state).all()
              or max(abs(np.fft.irfft(e)))>.96*self.scale)
        ratio=np.inf if hard else np.vdot(e,e).real/(np.vdot(d,d).real+.00167*self.scale**2)
        self.streak=self.streak+1 if ratio>6 else 0
        if hard or ratio>24 or self.streak>=2:
            self.trips.append(self.frame)
            self.h.fill(0);self.delta.fill(0);self.state.fill(0)
            if hard:self.r.fill(0)
            self.streak=0;self.ramp=4
            e=d
        elif self.streak:
            self.soft+=1
            e=d
        elif self.ramp:
            e=d+(e-d)*((5-self.ramp)/4)
            self.ramp-=1
        # Only disable the older reset condition inside the shared RES call.
        self.guard=False
        try:return super().filter_frame(x,d,e)
        finally:self.guard=True
