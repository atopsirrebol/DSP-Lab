from cascade import *
from train import RES
import torch as t,time,csv
root,models=map(Path,sys.argv[1:3])
m=RES();m.load_state_dict(t.load('res.pt',weights_only=True));m.eval()
st=Cascade(models/'official.onnx','res.onnx')
with open('timing.csv','w',newline='') as f,t.no_grad():
    log=csv.writer(f);log.writerow('case gain_error wave_error median_us p95_us max_us missed rtf'.split())
    for case in ['test/20000','stress/30009','test/20021']:
        a=np.fromfile(root/case/'pair.bin').reshape(-1,2)[:96000].T
        st.record=True
        ref=replay(st,a)
        z,v,e,_=map(np.array,zip(*st.trace))
        u=m(t.tensor(z[None]),t.zeros(1,1,48))[0][0].numpy()
        g=u[:,:32];g=g+.75*u[:,32:]**2*(1-g)
        y=limit(ola(e*np.pad(g.repeat(16,1),((0,0),(0,1)),mode='edge'),st.win,len(ref)))
        err=float(abs(y-ref).max())
        assert err<1e-4
        st.record=False;st.reset();times=[];out=[]
        for b in blocks(a):
            start=time.perf_counter_ns();out.append(st.push(b));times.append((time.perf_counter_ns()-start)/1000)
        out.append(st.flush());assert np.array_equal(np.concatenate(out),ref)
        log.writerow([case,abs(u-v).max(),err,np.median(times),np.percentile(times,95),max(times),sum(v>16000 for v in times),np.mean(times)/16000])
