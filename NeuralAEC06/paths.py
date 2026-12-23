from stream import Stream
from pathlib import Path
import numpy as np,sys,csv
root,models=map(Path,sys.argv[1:3])
streams={k:Stream(models/(k+'.onnx'),.12 if k=='scratch' else 1.) for k in ('official','scratch','fine')}
def db(a):return 10*np.log10(np.mean(a.astype(float)**2)+1e-20)
with open('paths.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['group','id','method',*np.arange(-1,2,.25)])
    for g in ['d0_jump0','d0_jump1','d1.8_jump0','d1.8_jump1']:
        for i in range(20000,20012):
            p=root/g/str(i)
            a=np.fromfile(p/'pair.bin').reshape(-1,2)[:96000].T
            ys={'aec3':np.fromfile(p/'aec.bin')[128:96128]}
            for k,st in streams.items():
                st.reset()
                ys[k]=np.concatenate([st.push(b) for b in a.reshape(2,-1,256).transpose(1,0,2)]+[st.flush()])
            for k,y in ys.items():
                assert len(y)==96000 and np.isfinite(y).all()
                w.writerow([g,i,k,*[round(db(a[1,j:j+4000])-db(y[j:j+4000]),5) for j in range(32000,80000,4000)]])
