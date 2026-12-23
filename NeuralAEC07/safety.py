from cascade import *
import csv
root,models=map(Path,sys.argv[1:3])
with open('safety.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow('case method resets peak over first_trip_s'.split())
    cases=['test/20021']+(['compare/0'] if '--archive' in sys.argv else [])
    for case in cases:
        n=96000 if case.startswith('test') else 770990
        a=np.fromfile(root/case/'pair.bin').reshape(-1,2)[:n].T
        st=Cascade(models/'scratch.onnx','res.onnx',.12,record=True)
        for flag in [False,True]:
            st.guard=flag
            y=replay(st,a)
            e=ola(np.array([r[2] for r in st.trace]),st.win,n)
            def row(k,v):
                log.writerow([case,k,len(st.trips),float(abs(v).max()),int(sum(abs(v)>=1)),st.trips[0]*.016 if st.trips else ''])
                f.flush()
            row('reset_only' if flag else 'raw',e)
            row('all' if flag else 'protected_res',y)
            if not flag:row('limit_only',limit(e))
    st=Cascade(models/'official.onnx','res.onnx')
    a=np.fromfile(root/'test/20000/pair.bin').reshape(-1,2)[:96000].T
    for fault in [np.nan,1e4]:
        st.reset();out=[]
        for j,b in enumerate(blocks(a)):
            if j==64:st.h.fill(fault)
            out.append(st.push(b))
        out.append(st.flush());y=np.concatenate(out)
        assert st.trips and np.isfinite(y).all() and abs(y).max()<1
        case='test/20000';row('inject_'+str(fault),y)
