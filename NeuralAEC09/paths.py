from bench import *
p=Path(sys.argv[4])
modes.clear();modes.update(single=dict(dual=False,lagged=True),dual={},lagged=dict(lagged=True))
nets.clear();nets.update(lag_auto=Live())
with open('steps.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['group','id','method',*np.arange(-1,2,.25)])
    for g in ('d0_jump0','d0_jump1','d1.8_jump0','d1.8_jump1'):
        for i in range(20000,20012):
            q=p/g/str(i)
            a=np.fromfile(q/'pair.bin').reshape(-1,2)[:96000].T
            ys={k:y for k,y,_ in variants(a)}
            ys['aec3']=np.fromfile(q/'aec.bin')[128:96128]
            for k,y in ys.items():
                w.writerow([g,i,k,*[db(a[1,j:j+4000])-db(y[j:j+4000]) for j in range(32000,80000,4000)]])
            f.flush()
