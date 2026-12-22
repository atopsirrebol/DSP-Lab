from pathlib import Path
import numpy as np,sys,wave,csv
def power(y):return np.mean(y*y)
def db(v):return 10*np.log10(v+1e-20)
def test(folder,tag):
    p=Path(folder);n=int((p/'length.txt').read_text())
    x,d=np.fromfile(p/'pair.bin').reshape(-1,2)[:n].T
    if tag!='real':
        with wave.open(str(p/'clean.wav')) as f:s=np.frombuffer(f.readframes(n),'<i2')/32768.
    def get(k):
        j=128 if k[0] in 'wp' else 0
        y=np.fromfile(p/(k+'.bin'))[j:j+n]
        assert len(y)==n and np.isfinite(y).all()
        return y
    assert max(abs(get('p0')-get('mdf3')))<1e-8
    for k in ['mdf3','mdf4']+['w'+str(j) for j in range(10)]+['p'+str(j) for j in range(11)]:
        y=get(k)
        def atten(a,b):
            j=slice(int(a*16000),int(b*16000))
            return db(power(d[j])/power(y[j]))
        def snr(a,b):
            j=slice(int(a*16000),int(b*16000))
            return db(power(s[j])/power(y[j]-s[j]))
        vals=[atten(3,16),atten(26,44),atten(46,48),db(power((d-y)[304000:368000]))] if tag=='real' else [atten(2,5),snr(5.1,6.9) if tag!="late" else "",snr(7,11),snr(8,10)]
        row=[tag,k,*[round(float(v),4) if v!="" else "" for v in vals],int(sum(abs(y)>=1))]
        print(*row);yield row
if __name__=='__main__':
    with open('metrics.csv','w',newline='') as f:
        out=csv.writer(f)
        out.writerow(['case','mode','far_db','mix_or_near_db','late_or_double_db','diff_or_middle_db','over'])
        for p,t in zip(sys.argv[1:],['real','synth','weak','shift','speech','late']):
            out.writerows(test(p,t))
