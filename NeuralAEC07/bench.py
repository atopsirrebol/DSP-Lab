from cascade import *
import csv,subprocess
from concurrent.futures import ThreadPoolExecutor
root,models,work,runner=map(Path,sys.argv[1:5])
def db(a):return 10*np.log10(np.mean(a.astype(float)**2)+1e-20)
with open('../NeuralAEC01/manifest.csv') as f:
    cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
if '--archive' in sys.argv:cases.insert(0,dict(group='compare',seed='0'))
def run(r):
    g,i=r['group'],r['seed'];hist=g=='compare';n=770990 if hist else 96000
    p=root/g/i;dest=work/g/i;dest.mkdir(exist_ok=True,parents=True)
    a=np.fromfile(p/'pair.bin').reshape(-1,2)[:n].T;d=a[1]
    np.pad(a.T,((0,640-n%640),(0,0))).tofile(dest/'pair.bin')
    subprocess.run([runner,dest/'pair.bin',dest/'aec.bin']+(['0'] if '--lab' in sys.argv else []),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    ys={'aec3':np.fromfile(dest/'aec.bin')[128:128+n]}
    st=Cascade(models/'official.onnx','res.onnx',guard=False,record=True)
    ys['protect']=replay(st,a)
    z,v,e,res=map(np.array,zip(*st.trace))
    ys['nkf']=ola(e,st.win,n);ys['res']=ola(res,st.win,n)
    st.guard=True;st.record=False
    ys['cascade']=replay(st,a)
    if not hist:np.save(dest/'prob.npy',v)
    rows=[]
    if hist:far=slice(48000,256000);near=slice(304000,368000)
    else:
        s=np.load(p/'truth.npz')['s'];idx=np.arange(n)
        far=slice(12800,int(r['start']));near=slice(55200,63680)
        dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
    for k,y in ys.items():
        assert len(y)==n and np.isfinite(y).all()
        if not hist:y.astype('f').tofile(dest/(k+'.f32'))
        def snr(j):return db(s[j])-db(y[j]-s[j])
        rows.append([g,i,r.get('drive',''),k,'' if hist else snr(dt),db(d[far])-db(y[far]),'' if hist else snr(near),db(y[near]-d[near]),abs(y).max(),sum(abs(y)>=1),len(st.trips) if k=='cascade' else '',st.over if k=='cascade' else ''])
    return rows
with open('scores.csv','w',newline='') as f,ThreadPoolExecutor(3) as pool:
    w=csv.writer(f);w.writerow('group seed drive method dt far near diff_dbfs peak over resets before_limit'.split())
    for j,rr in enumerate(pool.map(run,cases)):
        w.writerows(rr);f.flush()
        if j%10==0:print(j,flush=True)
