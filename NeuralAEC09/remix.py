"""Keep private audio in scratch. Replay 10 seconds of adaptation before adding speech."""
from bench import *
import subprocess
a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:256000].T
modes.clear();modes.update(single=dict(dual=False,lagged=True),lagged=dict(lagged=True),trust=dict(lagged=True,trust=True))
nets.clear();nets.update(safe=Live())
with open('remix.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('id ser method dt over'.split())
    for j in range(10):
        s=np.load(root/'test'/str(20000+j)/'truth.npz')['s']
        active=s!=0;ser=-10+5*(j%5)
        s*=10**((db(a[1,160000:][active])-db(s[active])+ser)/20)
        inp=a.copy();inp[1,160000:]+=s
        scale=max(1.,abs(inp).max()/.94,abs(s).max()/.94)
        inp/=scale;s/=scale
        ys={k:y for k,y,_ in variants(inp)}
        np.pad(inp.T,((0,640),(0,0))).tofile(work/'mix.bin')
        subprocess.run([sys.argv[4],work/'mix.bin',work/'aec.bin']+(['0'] if '--lab' in sys.argv else []),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        ys['aec3']=np.fromfile(work/'aec.bin')[128:256128]
        for k,y in ys.items():
            w.writerow([20000+j,ser,k,db(s[active])-db((y[160000:]-s)[active]),sum(abs(y)>=1)])
        f.flush()
