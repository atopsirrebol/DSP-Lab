"""Generate private test fixtures outside the repository."""
import sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,'../NeuralAEC10')
from tracker import Fast,N
root,paths,out=map(Path,sys.argv[1:4])
out.mkdir(exist_ok=True,parents=True)
cases=[('linear',paths/'d0_jump1/20000',96000),('stress',root/'stress/30009',96000),('drive',paths/'d1.8_jump1/20005',96000)]
if '--archive' in sys.argv:cases.insert(0,('archive',root/'compare/0',770990))
st=Fast(buffered=True)
for name,p,n in cases:
    a=np.fromfile(p/'pair.bin').reshape(-1,2)[:n].copy()
    a.tofile(out/(name+'.in'))
    st.reset();ts=[];ys=[]
    for b in np.pad(a.T,((0,0),(0,(-n)%N))).reshape(2,-1,N).transpose(1,0,2):
        start=time.perf_counter_ns();ys.append(st.push(b));ts.append((time.perf_counter_ns()-start)/1e3)
    y=np.concatenate(ys+[st.flush()])[:n]
    y.astype('<f4').tofile(out/(name+'.ref'))
    np.savetxt(out/(name+'.pytime'),ts)
    np.savetxt(out/(name+'.trace'),st.trace)
    print(name,np.percentile(ts,[50,95]),flush=True)
