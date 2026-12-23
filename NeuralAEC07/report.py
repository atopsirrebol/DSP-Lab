import csv,numpy as np
methods=['nkf','res','protect','cascade','aec3']
rows={k:{} for k in methods}
with open('scores.csv') as f:
    for r in csv.DictReader(f):
        if r['group']!='compare':rows[r['method']][r['seed']]=r
groups={}
with open('summary.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow('group method n dt far near dt_vs_nkf low high wins over resets'.split())
    for g in ['all','test','stress']:
        ids=[i for i,r in rows['nkf'].items() if g=='all' or r['group']==g]
        assert len(ids)==dict(all=80,test=50,stress=30)[g]
        groups[g]={}
        def get(k,key):return np.array([float(rows[k][i][key] or 0) for i in ids])
        for k in methods:
            delta=get(k,'dt')-get('nkf','dt')
            ci=np.percentile(np.random.default_rng(707).choice(delta,(4000,len(ids))).mean(1),[2.5,97.5])
            groups[g][k]=[round(get(k,j).mean(),4) for j in ['dt','far','near']]
            log.writerow([g,k,len(ids),*groups[g][k],round(delta.mean(),4),*ci.round(4),sum(delta>0),int(sum(get(k,'over'))),int(sum(get(k,'resets')))])
