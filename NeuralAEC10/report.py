import csv,numpy as np
from pathlib import Path
def read(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def subset(rows,key,val,k):
    return [r for r in rows if (val=='all' or r[key]==val) and r['method']==k]
def mean(q,key):return float(np.mean([float(r[key]) for r in q]))
def methods(rs):return list(dict.fromkeys(r['method'] for r in rs))
switch=read('switch');curves={};stats={}
with open('windows.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group method first250 recovered median_ms flags_in_window full_clip_flags paired_low paired_high'.split())
    for g in ['d0_jump1','d1.8_jump1','d0_jump0','d1.8_jump0']:
        curves[g]={};stats[g]={}
        for k in methods(switch):
            q=subset(switch,'group',g,k)
            if not q:continue
            assert len(q)==12
            a=np.array([list(r.values())[8:] for r in q],float)
            assert a.shape==(12,40)
            curves[g][k]=a.mean(0).round(3).tolist()
            times=[]
            for v in a[:,10:]:
                i=np.where((v[1:]>=15)&(v[:-1]>=15))[0]
                if len(i):times.append(int((i[0]+2)*50))
            ref={r['id']:float(r['first250']) for r in subset(switch,'group',g,'aec3')}
            delta=[float(r['first250'])-ref[r['id']] for r in q]
            ci=np.percentile(np.random.default_rng(1001).choice(delta,(4000,12)).mean(1),[2.5,97.5])
            stats[g][k]=round(mean(q,'first250'),3)
            w.writerow([g,k,stats[g][k],len(times),np.median(times) if times else '',sum(bool(r['first_hit_ms']) for r in q) if q[0]['events'] else '',sum(int(r['events']) for r in q) if q[0]['events'] else '',*ci.round(3)])
with open('summary.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['dataset','condition','method','n','metric','mean'])
    for file,key,fields,n in [('regression','group',['dt','far','near','over'],400),('clock','ppm',['late','delay_mae','rate_median'],90),('challenge','case',['early','later','dt_blocks'],240),('probe','time',['first250','next500'],24)]:
        if file=='probe' and not Path('probe.csv').exists():continue
        r=read(file)
        assert len(r)==n,(file,len(r))
        for g in ['all']+list(dict.fromkeys(a[key] for a in r)):
            if file=='challenge' and g=='all':continue
            for k in methods(r):
                q=subset(r,key,g,k)
                if q:
                    for m in fields:
                        if q[0][m]:w.writerow([file,g,k,len(q),m,round(mean(q,m),4)])
