import csv,numpy as np
def read(p):
    with open(p+'.csv') as f:return list(csv.DictReader(f))
rows=read('metrics')
with open('summary.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group model n dt_snr dt_sisdr near_snr far_db over vs_real low high wins'.split())
    for g in ['test','stress','all']:
        cases=[r for r in rows if r['group']==g or g=='all' and r['group']!='compare']
        base={r['seed']:float(r['dt_snr']) for r in cases if r['model']=='real'}
        assert len(base)==dict(test=50,stress=30,all=80)[g]
        for m in dict.fromkeys(r['model'] for r in cases):
            a=[r for r in cases if r['model']==m]
            delta=np.array([float(r['dt_snr'])-base[r['seed']] for r in a])
            ci=np.quantile(np.random.default_rng(88).choice(delta,(4000,len(a))).mean(1),[.025,.975])
            w.writerow([g,m,len(a),*[round(np.mean([float(r[k]) for r in a if r[k]]),4) for k in ['dt_snr','dt_sisdr','near_snr','far_db']],sum(int(r['over']) for r in a),round(delta.mean(),4),*ci.round(4),int(sum(delta>0))])
# Compare outputs from the same checkpoint, paired by scene.
with open('phase.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow('model n mean_delta low high wins'.split())
    for model in ('complex','tied'):
        def scores(name):
            return {(r['group'],r['seed']):float(r['dt_snr']) for r in rows
                    if r['group']!='compare' and r['model']==name}
        a,b=scores(model),scores(model+'_mag')
        assert a.keys()==b.keys() and len(a)==80
        d=np.array([a[k]-b[k] for k in a])
        ci=np.quantile(np.random.default_rng(88).choice(d,(4000,len(d))).mean(1),[.025,.975])
        w.writerow([model,len(d),round(d.mean(),5),*ci.round(5),int(sum(d>0))])
