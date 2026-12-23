from recover import *
from identify import db
import csv
root,models,work=map(Path,sys.argv[1:4])
with open('safety.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('case mode resets soft pre_peak pre_over post_peak'.split())
    for k in ['official','scratch']:
        st=Recovery(models/(k+'.onnx'),'mix.onnx',.12 if k=='scratch' else .2)
        for case in ['test/20021','compare/0']:
            a=np.fromfile(root/case/'pair.bin').reshape(-1,2)[:96000 if case.startswith('test') else 770990].T
            y=replay(st,a)
            assert np.isfinite(y).all()
            w.writerow([case,k,len(st.trips),st.soft,st.peak,st.over,max(abs(y))])
        for fault in [np.nan,1e4]:
            st.reset();out=[]
            for i,b in enumerate(blocks(a[:,:96000])):
                if i==64:st.h.fill(fault)
                out.append(st.push(b))
            out.append(st.flush());y=np.concatenate(out)
            assert np.isfinite(y).all() and len(st.trips)>0
            w.writerow(['inject_'+str(fault),k,len(st.trips),st.soft,st.peak,st.over,max(abs(y))])
with open('delay.csv') as f:data=list(csv.DictReader(f))
with open('drift.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('start end count lag_min lag_max apparent_ppm'.split())
    for a,b in [(.5,8),(10,16),(.5,16.5),(26,47)]:
        u=np.array([[float(r[k]) for k in ('time','phat_lag','fractional')] for r in data if a<=float(r['time'])<=b])
        w.writerow([a,b,len(u),min(u[:,1]),max(u[:,1]),np.polyfit(u[:,0],u[:,2],1)[0]*1e6/16000])
