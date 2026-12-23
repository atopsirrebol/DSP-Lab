import csv,numpy as np
def read(file):
    with open(file+'.csv') as f:return list(csv.DictReader(f))
rows=read('metrics')
models=['mlp','gru','lstm','gru_reset','lstm_reset']
with open('summary.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group model n far_db dt_snr near_snr near_brier change_brier over wins delta low high'.split())
    for g in ['test','stress','all','long']:
        group=[r for r in rows if r['group']!='compare' and (g=='all' or r['group']==g or (g=='long' and float(r['rt'])>=.65))]
        for m in models:
            sub=[r for r in group if r['model']==m]
            if m=='mlp':base={r['seed']:float(r['dt_snr']) for r in sub}
            assert len(sub)==len(base)
            diff=np.array([float(r['dt_snr'])-base[r['seed']] for r in sub])
            ci=np.quantile(np.random.default_rng(92).choice(diff,(4000,len(diff))).mean(1),[.025,.975])
            w.writerow([g,m,len(sub),*[round(np.mean([float(r[k]) for r in sub if r[k]]),4) for k in ['far_db','dt_snr','near_snr','near_brier','change_brier']],sum(int(r['over']) for r in sub),int(sum(diff>0)),round(diff.mean(),4),*ci.round(4)])