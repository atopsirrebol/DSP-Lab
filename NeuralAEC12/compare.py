"""Run from NeuralAEC12. See ../NeuralAEC11/reference.py for fixture generation."""
import numpy as np, sys, csv, subprocess
from pathlib import Path
root=Path(sys.argv[1])
rows=[]
for case in ('archive','linear','drive','stress'):
    p=root/(case+'.in')
    if not p.exists():continue
    d=np.fromfile(p,'<f8')[1::2]
    sl=slice(48000,256000 if case=='archive' else 52000)
    db=lambda x:10*np.log10(np.mean(x**2)+1e-20)
    near=slice(304000,368000)
    times={48:[],16:[],0:[]}
    for k in range(3):
        for delay in np.roll([48,16,0],k):
            exe=sys.argv[2] if delay==48 else sys.argv[3]
            cmd=[str(Path(exe).resolve()),'../NeuralAEC07/res.onnx']+(['one'] if delay==16 else [])
            packet=root/f'{case}.{delay}.pkt'
            with p.open('rb') as src,packet.open('wb') as dst:
                subprocess.run(cmd,stdin=src,stdout=dst,check=True)
            a=np.fromfile(packet,'<f4').reshape(-1,304)
            assert np.isfinite(a).all() and np.array_equal(a[:,0],np.arange((len(d)+255)//256))
            times[delay].extend(a[:,1])
            if delay==48:baseline=a.copy()
            assert np.array_equal(a[:,9:12],baseline[:,9:12])
            if k!=2:continue
            y=a[:,48:].ravel()[:len(d)].astype(float)
            t=np.asarray(times[delay],float)
            rows.append([case,delay,len(t),*np.percentile(t,[50,95,99,99.9,100]),sum(t>16000),
                         db(d[sl])-db(y[sl]) if case!='stress' else '',
                         db(y[near]-d[near]) if case=='archive' else '',max(abs(y))])
with open('compare.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('case lookahead_ms blocks p50_us p95_us p99_us p999_us max_us misses attenuation_db near_delta_dbfs peak'.split())
    for row in rows:w.writerow([round(x,6) if isinstance(x,float) else x for x in row])