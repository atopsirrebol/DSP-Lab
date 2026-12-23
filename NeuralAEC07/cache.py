import sys,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../NeuralAEC06')
from stream import Stream
from features import bands
root,models,work=map(Path,sys.argv[1:4])
work.mkdir(exist_ok=True,parents=True)
class Recorder(Stream):
    def filter_frame(self,x,d,e):
        self.records.append(bands(x,d,e))
        return e
def prepare(i):
    p=root/'full'/str(i)
    src=np.fromfile(p/'pair.bin').reshape(-1,2)[:96000].T
    st=Recorder(models/'official.onnx');st.records=[]
    for b in src.reshape(2,-1,256).transpose(1,0,2):st.push(b)
    st.flush()
    s=np.load(p/'truth.npz')['s']
    S=np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(s,512,mode='reflect'),1024)[::256]*st.win)
    np.savez(work/(str(i)+'.npz'),power=np.array(st.records),target=power(S))
    if i%20==0:print(i,flush=True)
from features import power
with ThreadPoolExecutor(4) as pool:list(pool.map(prepare,range(10000,10160)))
