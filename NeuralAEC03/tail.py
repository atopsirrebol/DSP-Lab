"""Pair fixed waveforms, direct/early path, delay, excitation, SER and diffuse energy."""
from pathlib import Path
import sys,csv,os,subprocess as sp
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../NeuralAEC01')
from mix import bank,read_voice,conv,rms,N,FS
root,work,exe=map(Path,sys.argv[1:4]);dev=bank(root,'dev')
os.environ.pop('AEC_RESET_EACH_FRAME',None)
def case(seed):
    rng=np.random.default_rng(seed)
    a,b=rng.choice(list(dev),2,replace=False)
    x=.05*read_voice(dev[a],rng)[0];s=read_voice(dev[b],rng)[0]
    j=slice(2*FS,5*FS);s[:j.start]=0;s[j.stop:]=0
    ser=5*(seed%5-2)
    diffuse=rng.normal(size=FS);diffuse[:320]=0
    early=np.zeros(FS);early[0]=1;early[[52,120,231]]=[.23,-.19,.12]
    noise=rng.normal(0,.0005,N)
    rows=[]
    for decay in [.2,.7]:
        tail=diffuse*10**(-3*np.arange(FS)/(FS*decay))
        echo=np.pad(conv(x,early+.4*tail/np.linalg.norm(tail)),(96,0))[:N]
        echo*=.03/rms(echo[j])
        near=s*.03*10**(ser/20)/rms(s[j])
        d=near+echo+noise
        scale=max(1.,max(abs(d))/.94)
        p=work/'tail'/str(seed)/str(decay);p.mkdir(exist_ok=True,parents=True)
        np.pad(np.column_stack([x,d])/scale,((0,128),(0,0))).tofile(p/'pair.bin')
        for model in ['mlp','gru','lstm']:
            sp.run([exe,p,model+'.txt'],check=True)
            y=np.fromfile(p/'net.bin')[128:128+N]*scale
            assert np.isfinite(y).all() and len(y)==N
            rows.append([seed,ser,decay,model,round(20*np.log10(rms(near[j])/rms(y[j]-near[j])),5)])
    return rows
with open('tail.csv','w',newline='') as f,ThreadPoolExecutor(4) as pool:
    w=csv.writer(f);w.writerow(['seed','ser','decay','model','dt_snr'])
    for rows in pool.map(case,range(70000,70025)):w.writerows(rows)