from pathlib import Path
import sys,numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../NeuralAEC07')
from cascade import Stream,replay,bands
from features import power
root,models,work=map(Path,sys.argv[1:4])
work.mkdir(parents=True,exist_ok=True)
class Recorder(Stream):
    def filter_frame(self,x,d,e):
        self.records.append(bands(x,d,e))
        return e
def rms(a):return np.sqrt(np.mean(a*a)+1e-12)
def prepare(i):
    rng=np.random.default_rng(808+i)
    p=root/'full'/str(i)
    x=np.fromfile(p/'pair.bin').reshape(-1,2)[:96000,0]
    s=np.load(p/'truth.npz')['s']
    x=x/rms(x)*rng.uniform(.05,.13)
    # Random smooth, diffuse filters. No measured IR in the training set.
    length=int(rng.choice([1024,2048,4096]))
    h=rng.normal(size=length)*np.exp(-np.arange(length)*4/length)
    h=np.convolve(h,np.hanning(int(rng.integers(4,24))))
    h=np.pad(h,(int(rng.integers(16,100)),0))
    echo=np.convolve(x,h)[:len(x)]
    echo*=rms(x)*rng.uniform(.55,1.3)/rms(echo)
    s*=rms(echo)*rng.uniform(.2,1.3)/rms(s)
    d=echo+s+rng.normal(0,.0005,len(x))
    scale=max(1.,abs(d).max()/.94,abs(x).max()/.94)
    st=Recorder(models/'official.onnx');st.records=[]
    replay(st,np.stack([x,d])/scale)
    S=np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(s/scale,512,mode='reflect'),1024)[::256]*st.win)
    np.savez(work/(str(i)+'.npz'),power=np.array(st.records),target=power(S))
with ThreadPoolExecutor(3) as pool:list(pool.map(prepare,range(10000,10160)))
