"""Evaluate public scenes and optional original archive. All waveforms stay outside git."""
import csv,sys,os,shutil,subprocess as sp,time
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
root,work,exe=map(Path,sys.argv[1:4])
env=dict(os.environ);env.pop('AEC_RESET_EACH_FRAME',None)
models=['mlp','gru','lstm','gru_reset','lstm_reset']
with open('../NeuralAEC01/manifest.csv') as f:
    cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
if '--archive' in sys.argv:cases.append(dict(group='compare',seed='0',ser='',rt=''))
def level(a):return 10*np.log10(np.mean(a*a)+1e-20)
def run(r):
    group,seed=r['group'],r['seed']
    src=root/group/seed
    archive=group=='compare'
    n=770990 if archive else 96000
    d=np.fromfile(src/'pair.bin').reshape(-1,2)[:n,1]
    if archive:
        far=slice(48000,256000);near=slice(304000,368000)
    else:
        with np.load(src/'truth.npz') as truth:s=truth['s'];labels=truth['labels']
        idx=np.arange(n)
        far=slice(12800,int(r['start']))
        near=slice(55200,63680)
        dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
    result=[]
    for name in models:
        dst=work/group/seed/name;dst.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/'pair.bin',dst/'pair.bin')
        sp.run([exe,dst,name.split('_')[0]+'.txt'],check=True,
               env=dict(env,AEC_RESET_EACH_FRAME='1') if '_' in name else env)
        y=np.fromfile(dst/'net.bin')[128:128+n]
        assert len(y)==n and np.isfinite(y).all()
        def snr(j):
            return round(level(s[j])-level(y[j]-s[j]),5) if not archive and level(s[j])>-100 else ''
        scores=['','']
        if not archive:
            states=np.loadtxt(dst/'state.csv',delimiter=',',skiprows=1)[:750,3:5]
            scores=np.mean((states-labels)**2,axis=0).round(6)
        result.append([group,seed,r['ser'],r['rt'],name,round(level(d[far])-level(y[far]),5),
                       '' if archive else snr(dt),snr(near),round(level(y[near]-d[near]),5),
                       *scores,int(np.sum(abs(y)>=1))])
    return result
src=root/'test/20000'
with open('timing.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow('model max_error net_us net_rtf pipeline_rtf'.split())
    for name in models[:3]:
        dump=work/(name+'.bin')
        t=sp.check_output([exe,src/'examples.bin',name+'.txt',dump],env=env)
        us=np.median(np.fromstring(t.decode(),sep=' ')[1:])
        error=np.max(abs(np.load(work/(name+'.npy'))-np.fromfile(dump).reshape(-1,18)))
        assert error<1e-4,error
        tmp=work/'speed';tmp.mkdir(exist_ok=True)
        shutil.copyfile(src/'pair.bin',tmp/'pair.bin')
        times=[]
        for _ in range(8):
            start=time.perf_counter()
            sp.run([exe,tmp,name+'.txt'],check=True,env=env)
            times.append((time.perf_counter()-start)/6)
        log.writerow([name,error,us,us/8000,np.median(times[1:])])
with open('metrics.csv','w',newline='') as f,ThreadPoolExecutor(4) as pool:
    log=csv.writer(f);log.writerow('group seed ser rt model far_db dt_snr near_snr diff_dbfs near_brier change_brier over'.split())
    for rows in pool.map(run,cases):log.writerows(rows);f.flush()