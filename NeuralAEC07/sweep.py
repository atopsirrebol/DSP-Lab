from cascade import *
import csv
root,models=map(Path,sys.argv[1:3])
a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
def db(v):return 10*np.log10(np.mean(v.astype(float)**2)+1e-20)
with open('sweep.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow('model ratio resets resets_far resets_near far_db diff_dbfs prelimit_peak prelimit_over'.split())
    for k in ['official','scratch']:
        for ratio in [6,24,96,1e20]:
            st=Cascade(models/(k+'.onnx'),'res.onnx',scale=.12 if k=='scratch' else 1.,ratio=ratio)
            y=replay(st,a)
            times=np.array(st.trips)*.016
            far=slice(48000,256000);near=slice(304000,368000)
            log.writerow([k,ratio,len(times),sum((times>=3)&(times<16)),sum((times>=19)&(times<23)),db(a[1,far])-db(y[far]),db(y[near]-a[1,near]),st.peak,st.over])
            f.flush()
