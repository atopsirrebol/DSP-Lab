"""Run from NeuralAEC11. Scratch directory contains reference.py outputs."""
import csv,sys,time,subprocess
from pathlib import Path
import numpy as np
root=Path(sys.argv[1])
rows=[]
for name in ['archive','linear','stress','drive']:
    p=lambda ext:root/(name+'.'+ext)
    if not p('in').exists():continue
    y=np.fromfile(p('ref'),'<f4').astype(float)
    d=np.fromfile(p('in'),'<f8')[1::2]
    trace=np.loadtxt(p('trace'))
    def report(label,t,z,flags,wall):
        err=np.linalg.norm(y-z)
        sl=slice(48000,256000 if name=='archive' else 52000)
        db=lambda a,b:20*np.log10(np.linalg.norm(a)/np.linalg.norm(b))
        rows.append(dict(case=name,engine=label,samples=len(z),runs=len(t)//len(trace),
          median_us=np.median(t),p95_us=np.percentile(t,95),max_us=max(t),misses=int(sum(np.array(t)>16000)),
          push_rtf=np.mean(t)/16000,wall_ms=wall,max_error=max(abs(y-z)),
          snr_db=db(y,y-z) if err else '',flag_mismatch=flags,
          attenuation_db=db(d[sl],z[sl]) if name!='stress' else '',peak=max(abs(z))))
    report('Python',np.loadtxt(p('pytime')),y,0,'')
    bins=sys.argv[2:]
    times=[[] for b in bins];walls=[[] for b in bins]
    for k in range(3):
        for j in np.roll(np.arange(len(bins)),k):
            exe=Path(bins[j]).resolve()
            with p('in').open('rb') as src,p('pkt').open('wb') as sink:
                start=time.perf_counter()
                subprocess.run([exe,'../NeuralAEC07/res.onnx'],stdin=src,stdout=sink,check=True)
                walls[j].append(1000*(time.perf_counter()-start))
            a=np.fromfile(p('pkt'),'<f4').reshape(-1,304)
            assert np.isfinite(a).all() and np.array_equal(a[:,0],trace[:,0])
            z=a[:,48:].flatten()[:len(y)].astype(float)
            flags=np.any(a[:,[10,9,11]]!=trace[:,[5,6,8]],axis=1).sum()
            times[j].extend(a[:,1].astype(float))
            if flags or max(abs(y-z))>1e-4:raise ValueError((name,exe,flags,max(abs(y-z))))
            if k==2:report(exe.stem,times[j],z,flags,np.median(walls[j]))
with open('results.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader()
    for r in rows:w.writerow({k:format(v,'.7g') if isinstance(v,float) else v for k,v in r.items()})
