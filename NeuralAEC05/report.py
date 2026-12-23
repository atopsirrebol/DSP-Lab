import csv,json,numpy as np
from pathlib import Path
def read(name):
    with open(name+'.csv') as f:
        r=csv.reader(f);next(r);return list(r)
scores=read('scores');steps=read('steps')
assert len(scores)==560 and len(steps)==288
def mean(rows):
    result={}
    for k in dict.fromkeys(r[2] for r in rows):
        a=np.array([r[3:] for r in rows if r[2]==k],float)
        assert np.isfinite(a).all()
        result[k]=a.mean(0).round(3).tolist()
    return result
print(mean(scores))
groups={g:mean([r for r in steps if r[0]==g]) for g in sorted(set(r[0] for r in steps))}
for g,v in groups.items():
    print(g,{k:[round(float(np.mean(a[i:j])),2) for i,j in [(4,5),(8,12)]] for k,a in v.items()})
Path('index.html').write_text(Path('chart.tpl').read_text(encoding='utf8').replace('GROUPS',json.dumps(groups)),encoding='utf8')
with open('paired.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['metric','vs','mean','low','high','wins'])
    for j,name in [(3,'dt'),(4,'far')]:
        def values(k):return {(r[0],r[1]):float(r[j]) for r in scores if r[2]==k}
        for k in ('KF','half'):
            a,b=values('NKF'),values(k)
            assert a.keys()==b.keys() and len(a)==80
            delta=np.array([a[i]-b[i] for i in a])
            ci=np.quantile(np.random.default_rng(105).choice(delta,(4000,80)).mean(1),[.025,.975])
            w.writerow([name,k,round(delta.mean(),4),*ci.round(4),sum(delta>0)])
