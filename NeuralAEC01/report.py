from pathlib import Path
import numpy as np,csv,collections
def read(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def mean(a):
    return round(float(np.mean(a)),3) if len(a) else ''
def summary():
    rows=read('metrics')
    groups=list(dict.fromkeys(r['group'] for r in rows))
    models=list(dict.fromkeys(r['model'] for r in rows))
    assert len(models)==14
    with open('summary.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('group ser model n far_db dt_snr near_snr mic_diff_dbfs paired_vs_old low high wins'.split())
        for group in groups:
            for ser in (['all','-10','-5','0','5','10'] if group in ['test','stress'] else ['all']):
                sub=[r for r in rows if r['group']==group and (ser=='all' or r['ser']==ser)]
                old={r['seed']:r['dt_snr'] for r in sub if r['model']=='old_net'}
                for model in models:
                    m=[r for r in sub if r['model']==model]
                    assert len(m)==len(old)
                    vals=[mean([float(r[c]) for r in m if r[c]]) for c in ['far_db','dt_snr','near_snr','mic_diff_dbfs']]
                    delta=np.array([float(r['dt_snr'])-float(old[r['seed']]) for r in m if r['dt_snr']])
                    interval=['','']
                    if len(delta)>=6:
                        boot=np.random.default_rng(701).choice(delta,(4000,len(delta))).mean(1)
                        interval=list(np.round(np.quantile(boot,[.025,.975]),3))
                    w.writerow([group,ser,model,len(m),*vals,mean(delta),*interval,int(sum(delta>0)) if len(delta) else ''])
if __name__=='__main__':summary()
