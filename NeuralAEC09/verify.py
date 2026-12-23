from live import *
from shadow import run
import time,csv
root,work=map(Path,sys.argv[1:3])
rng=np.random.default_rng(909)
x=rng.normal(0,.1,N*40)
h=rng.normal(0,.01,4096)
# Fixed forward path versus direct convolution, bypassing promotions and updates.
m=Shadow()
m.fg[:]=m.bg[:]=np.fft.rfft(h.reshape(16,N),2*N)
m.weight.fill(0)
z=np.concatenate([m.push(np.stack([b,np.zeros(N)])) for b in x.reshape(-1,N)])
err=abs(z+np.convolve(x,h)[:len(x)]).max()
assert err<1e-12
m.bg.fill(np.nan)
y=m.push(np.stack([x[:N],np.zeros(N)]))
assert np.isfinite(y).all() and np.isfinite(m.bg).all() and m.events[-1][4]=='rollback'
print('FIR max error',err,'rollback OK')
st=Live()
with open('timing.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow('id median_us p95_us max_us missed max_error'.split())
    for g,i in [('test','20000'),('test','20021'),('stress','30009')]:
        a=np.fromfile(root/g/i/'pair.bin').reshape(-1,2)[:96000].T
        st.reset();out=[];times=[]
        for b in a.reshape(2,-1,N).transpose(1,0,2):
            start=time.perf_counter_ns()
            out.append(st.push(b));times.append((time.perf_counter_ns()-start)/1000)
        y=np.concatenate(out+[st.flush()])
        err=abs(y-np.fromfile(work/(i+'_safe.f32'),dtype='f')).max()
        assert len(y)==96000 and err<1e-5
        log.writerow([i,np.median(times),np.percentile(times,95),max(times),sum(t>16000 for t in times),err])
