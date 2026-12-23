from model import *
from pathlib import Path
import subprocess as sp,csv,sys
from concurrent.futures import ThreadPoolExecutor
root,work,exe=map(Path,sys.argv[1:4])
work.mkdir(exist_ok=True,parents=True)
def prepare(seed):
    p=root/'full'/str(seed)
    d=work/str(seed);d.mkdir(exist_ok=True)
    pair=np.fromfile(p/'pair.bin').reshape(-1,2)
    pair.tofile(d/'pair.bin')
    sp.run([exe,d,'../NeuralAEC01/full.txt'],check=True)
    e=np.fromfile(d/'mdf3.bin')[:96000]
    return (*features(pair[:96000],e),T.tensor(np.load(p/'truth.npz')['s'],dtype=T.float32))
with ThreadPoolExecutor(4) as pool:data=list(pool.map(prepare,range(10000,10160)))
print('ready',flush=True)
with open('learning.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow(['model','epoch','loss'])
    for kind in ['real','complex','tied']:
        T.manual_seed(104);rng=np.random.default_rng(34)
        net=Mask(kind)
        opt=T.optim.AdamW(net.parameters(),lr=.003)
        for epoch in range(12):
            scores=[]
            for ids in rng.permutation(160*5).reshape(-1,10):
                batch=[]
                for idx in ids:
                    x,e,s=data[idx//5]
                    k=int(rng.integers(0,655))
                    batch.append((x[k:k+97],e[k:k+97],s[k*H:(k+96)*H]))
                x,e,s=map(T.stack,zip(*batch))
                a,c,_=net(x,T.zeros(1,len(ids),40))
                y=ola(e*T.complex(a,c))
                loss=losses(y,s)
                assert T.isfinite(loss)
                opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(net.parameters(),3);opt.step()
                scores.append(loss.item())
            log.writerow([kind,epoch+1,np.mean(scores)]);f.flush()
            print(kind,epoch+1,np.mean(scores),flush=True)
        T.save(net.state_dict(),kind+'.pt')