from recover import *
from identify import apply,db
from cascade import ola
from concurrent.futures import ThreadPoolExecutor
import csv
root,models,old,work=map(Path,sys.argv[1:5])
v7='../NeuralAEC07/res.onnx'
def make(cls,path,scale=1.):
    return cls(models/'official.onnx',path,scale=scale,record=True)
def extra(st,net,n):
    # Replay the exact same NKF features through a different RES.
    import onnxruntime as ort
    opt=ort.SessionOptions();opt.intra_op_num_threads=1
    session=ort.InferenceSession(str(net),opt,providers=['CPUExecutionProvider'])
    h=np.zeros((1,1,48),'f');out=[]
    for z,_,e,_ in st.trace:
        g,h=session.run(None,dict(frame=z[None,None],state=h))
        u=g[0,0];v=u[:32]+.75*u[-1]**2*(1-u[:32])
        out.append(e*np.pad(v.repeat(16),(0,1),mode='edge'))
    return limit(ola(np.array(out),st.win,n))
def real():
    n=770990
    a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:n].T;x,d=a
    p=old/'compare/0'
    assert np.array_equal(np.fromfile(p/'pair.bin').reshape(-1,2)[:n].T,a)
    ys={'aec3':np.fromfile(p/'aec.bin')[128:128+n]}
    counts={};probs={}
    for label,cls,scale in [('v7',Cascade,1.),('recovery',Recovery,1.),('level',Recovery,.35)]:
        st=make(cls,v7,scale)
        ys[label]=replay(st,a)
        counts[label]=len(st.trips)
        probs[label]=np.mean([v[-1] for _,v,_,_ in st.trace[188:1000]])
        if label=='recovery':
            for k in ('control','mix'):
                ys[k]=extra(st,k+'.onnx',n);counts[k]=len(st.trips)
        if label=='v7':ys['mix_old']=extra(st,'mix.onnx',n);counts['mix_old']=len(st.trips)
    h=np.load(work/'room.npy')
    ys['room']=d-apply(x,h)
    # Fixed calibration, evaluated separately from the blind model.
    class Fixed(Cascade):
        def filter_frame(self,x,d,e):
            return super().filter_frame(x,d,self.residual[self.frame])
    st=make(Fixed,'mix.onnx')
    q=np.pad(ys['room'],(0,(-n)%256))
    st.residual=np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(q,512,mode='reflect'),1024)[::256]*st.win).astype('F')
    ys['room_res']=replay(st,a)
    with open('real.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('method legacy validation held near_change peak over resets old_near_score'.split())
        for k,y in ys.items():
            assert np.isfinite(y).all()
            j=slice(304000,368000)
            w.writerow([k,*[db(d[l*16000:r*16000])-db(y[l*16000:r*16000]) for l,r in [(3,16),(8,10),(10,16)]],db(y[j]-d[j]),abs(y).max(),sum(abs(y)>=1),counts.get(k,''),probs.get(k,'')])
def public(r):
    g,i=r['group'],r['seed'];p=root/g/i;n=96000
    a=np.fromfile(p/'pair.bin').reshape(-1,2)[:n].T
    s=np.load(p/'truth.npz')['s'];idx=np.arange(n)
    far=slice(12800,int(r['start']));near=slice(55200,63680)
    dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
    st=make(Recovery,v7,.2 if "--low" in sys.argv else 1.)
    ys={'recovery':replay(st,a)}
    for k in ('control','mix'):ys[k]=extra(st,k+'.onnx',n)
    for k,file in [('aec3','aec3'),('v7','cascade')]:
        ys[k]=np.fromfile(old/g/i/(file+'.f32'),dtype='f')
    rows=[]
    for k,y in ys.items():
        assert len(y)==n and np.isfinite(y).all()
        def snr(j):return db(s[j])-db(y[j]-s[j])
        rows.append([g,i,k,snr(dt),db(a[1,far])-db(y[far]),snr(near),sum(abs(y)>=1),len(st.trips) if k not in ('aec3','v7') else ''])
    return rows
if '--real' in sys.argv:real()
if '--public' in sys.argv:
    with open('../NeuralAEC01/manifest.csv') as f:cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
    with open('low.csv' if '--low' in sys.argv else 'public.csv','w',newline='') as f,ThreadPoolExecutor(3) as pool:
        log=csv.writer(f);log.writerow('group id method dt far near over resets'.split())
        for rows in pool.map(public,cases):log.writerows(rows);f.flush()
