from pathlib import Path
import csv, numpy as np, json
methods='official scratch fine aec3 aligned prior nodh reset'.split()
rows={}
for k in methods:
    with open(k+'_scores.csv') as f:
        rows[k]={r['seed']:r for r in csv.DictReader(f) if r['group']!='compare'}
    assert len(rows[k])==80 and rows[k].keys()==rows['official'].keys()
groups={}
with open('summary.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group method n dt_snr far_db near_snr delta low high wins over'.split())
    for g in ['all','test','stress']:
        groups[g]={}
        ids=[i for i,r in rows['official'].items() if g=='all' or r['group']==g]
        def series(k,key):return np.array([float(rows[k][i][key]) for i in ids])
        for k in methods:
            diff=series(k,'dt_snr')-series('official','dt_snr')
            ci=np.percentile(np.random.default_rng(606).choice(diff,(4000,len(ids))).mean(1),[2.5,97.5])
            avg=[round(series(k,key).mean(),4) for key in ['dt_snr','far_db','near_snr']]
            groups[g][k]=avg
            w.writerow([g,k,len(ids),*avg,round(diff.mean(),4),*ci.round(4),int(sum(diff>0)),int(series(k,'over').sum())])
if __name__=='__main__':print(groups['all'])
