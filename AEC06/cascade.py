"""Apply AEC04 Q6 to unaligned and tracked MDF in isolated scratch folders."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil,sys,subprocess as sp,numpy as np,csv
def db(y):return 10*np.log10(np.mean(y*y)+1e-20)
with TemporaryDirectory() as tmp,open('cascade.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('scene model all_db late_db snr_db over'.split())
    q=Path(tmp)
    for p in sorted(Path(sys.argv[1]).iterdir()):
        if not (p/'pair.bin').exists():continue
        shutil.copyfile(p/'pair.bin',q/'pair.bin')
        pair=np.fromfile(q/'pair.bin').reshape(-1,2)
        n=min(770990,len(pair)-128) if p.name=='original' else 256000
        d=pair[:n,1]
        for k in ('a0','a7'):
            shutil.copyfile(p/(k+'.bin'),q/'mdf3.bin')
            sp.run([sys.argv[2],q],check=True)
            shutil.copyfile(q/'q6.bin',p/(k+'q6.bin'))
            y=np.fromfile(q/'q6.bin')[128:128+n]
            assert len(y)==n and np.isfinite(y).all()
            snr=''
            if (p/'truth.npz').exists():
                j=slice(96000,176000);s=np.load(p/'truth.npz')['s'][j]
                snr=round(db(s)-db(y[j]-s),4)
            def att(lo):
                j=slice(lo*16000,256000)
                return round(db(d[j])-db(y[j]),4)
            w.writerow([p.name,k+'q6',att(3),att(12),snr,int(sum(abs(y)>=1))])
            f.flush()
