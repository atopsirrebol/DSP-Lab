"""Aggregate local timing traces. Never export audio or per-block signals."""
import numpy as np,csv,sys
from pathlib import Path
with open('stability.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow('run blocks clock p50_us p99_us p999_us worst_us misses peak rss_first_kib rss_max_kib rss_last_kib'.split())
    for name,n in [('soak',225000),('repeat',225000),('one',225000),('paced',7500),('hires',7500),('five',18750)]:
        a=np.loadtxt(Path(sys.argv[1])/(name+'.csv'),skiprows=1,delimiter=',')
        assert a.shape==(n,6) and np.isfinite(a).all() and max(a[:,3])<1
        mem=a[a[:,5]>0,5].astype(int)
        for key,t in [('push',a[:,0]),('tracker',a[:,1]),('ORT',a[:,2]),('other',a[:,0]-a[:,1]-a[:,2]),('response',a[:,4])]:
            if max(t)==0:continue
            w.writerow([name,n,key,*np.round(np.percentile(t,[50,99,99.9,100]),2),sum(t>16000),max(a[:,3]),mem[0],max(mem),mem[-1]])
