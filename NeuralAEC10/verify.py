from common import *
import time
st=Fast(buffered=True)
with open('timing.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('case median_us p95_us max_us misses max_error'.split())
    for g,i in [('d0_jump1',20000),('d0_jump1',20005),('d1.8_jump1',20009)]:
        a,_=original(g,i)
        st.reset();times=[];out=[]
        for b in a.reshape(2,-1,N).transpose(1,0,2):
            t=time.perf_counter_ns();out.append(st.push(b));times.append((time.perf_counter_ns()-t)/1000)
        assert [len(o) for o in out[:4]]==[0,0,0,256]
        out.append(st.flush());y=np.concatenate(out)
        expected=np.fromfile(work/f'{g}_{i}_buffered.f32',dtype='f')
        diff=abs(y-expected).max()
        assert diff<1e-5 and len(y)==96000
        w.writerow([g+'_'+str(i),np.median(times),np.percentile(times,95),max(times),sum(t>16000 for t in times),diff])
# Once an output block is returned, changing later input must not alter it.
a,_=original('d0_jump1',20000)
y=run(st,a);z=a.copy();z[:,191*N:]=0
assert np.array_equal(y[:188*N],run(st,z)[:188*N])
