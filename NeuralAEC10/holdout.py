"""Additional delay-step times and sizes selected after the initial probe."""
from common import *
a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
nets={'v9':Live(),'buffered':Fast(buffered=True),'transfer':Fast(buffered=True,transfer=True)}
with open('holdout.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('time step method first250 next500 moves'.split())
    for sec,shift in zip([4.35,6.23,8.47,10.18,12.62,14.36],[130,375,61,256,481,171]):
        start=round(sec*16000);n=64000+int(1000*(sec%1))
        b=a[:,start-n:start+16000].copy()
        b[1,n:]=a[1,start-shift:start+16000-shift]
        for k in ['aec3',*nets]:
            y=aec(b,'extra') if k=='aec3' else run(nets[k],b)
            w.writerow([sec,shift,k,erle(b[1,n:n+4000],y[n:n+4000]),erle(b[1,n+4000:n+12000],y[n+4000:n+12000]),len(nets[k].moves) if k=='transfer' else ''])
            f.flush()
