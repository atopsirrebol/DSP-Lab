from recover import *
from calibrated import Calibrated
from identify import db,apply
import csv
root,work=map(Path,sys.argv[1:3])
x,d=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
h=np.load(work/'room.npy')
models={'old':'../NeuralAEC07/res.onnx','control':'control.onnx','mix':'mix.onnx'}
nets={k:Calibrated(h,v) for k,v in models.items()}
nets['preserve']=Calibrated(h,'mix.onnx',True)
with open('remix.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('id ser method dt far'.split())
    for j in range(-1,20):
        if j==-1:
            for k,net in nets.items():
                y=replay(net,np.stack([x,d]))
                w.writerow(['archive','',k,'',db(d[160000:256000])-db(y[160000:256000])])
            continue
        a=160000-4096;b=256000
        s=np.load(root/'test'/str(20000+j)/'truth.npz')['s']
        active=s!=0;ser=-10+5*(j%5)
        s=s*10**((db(d[160000:b][active])-db(s[active])+ser)/20)
        inp=np.stack([x[a:b],d[a:b]+np.pad(s,(4096,0))])
        out={'fir':inp[1]-apply(inp[0],h)}
        for k,net in nets.items():out[k]=replay(net,inp)
        for k,y in out.items():
            err=y[4096:]-s
            w.writerow([20000+j,ser,k,db(s[active])-db(err[active]),db(d[160000:b][~active])-db(err[~active])])
