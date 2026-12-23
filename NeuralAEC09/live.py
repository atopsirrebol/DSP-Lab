from shadow import Shadow,N
import sys,numpy as np
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(1,str(base.parent/'NeuralAEC08'))
from calibrated import Calibrated
from features import bands,features
class Live(Calibrated):
    def __init__(self,auto=True,preserve=False,lagged=True,trust=True):
        self.trust=trust;self.lagged=lagged;self.auto=auto
        super().__init__([1.],base.parent/'NeuralAEC07/res.onnx',preserve)
    def reset(self):
        super().reset()
        self.front=Shadow(lagged=self.lagged,trust=self.trust);self.rms2=.0036
    def residual(self,block):
        return self.front.push(block)
    def feature(self,x,d,e):
        p=bands(x,d,e)
        # Hann window energy 384. Use the reference only to set feature scale.
        self.rms2=.92*self.rms2+.08*float(p[0].mean())/384
        gain=np.clip(.06/np.sqrt(self.rms2+1e-8),.25,2.) if self.auto else 1.
        return features((p*gain**2).astype('f'))
if __name__=='__main__':
    import argparse,soundfile as sf
    p=argparse.ArgumentParser()
    p.add_argument('input');p.add_argument('output')
    p.add_argument('--preserve',action='store_true');p.add_argument('--fixed',action='store_true')
    args=p.parse_args()
    st=Live(not args.fixed,args.preserve)
    with sf.SoundFile(args.input) as src:
        if src.samplerate!=16000 or src.channels!=2 or not src.frames:p.error('Expected 16 kHz stereo: reference, mic')
        left=src.frames
        with sf.SoundFile(args.output,'x',samplerate=16000,channels=1,format='WAV',subtype='FLOAT') as dst:
            for _ in range(max(3,(src.frames+255)//256)):
                y=st.push(src.read(256,dtype='float64',fill_value=0).T)[:left]
                dst.write(y);left-=len(y)
            dst.write(st.flush()[:left]);assert dst.tell()==src.frames
