import csv,numpy as np
def read(file):
    with open(file+'.csv') as f:return list(csv.DictReader(f))
with open('summary.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('set method count dt far near resets over'.split())
    for name in ['public','low','remix']:
        rows=read(name)
        for k in dict.fromkeys(r['method'] for r in rows):
            q=[r for r in rows if r['method']==k and r.get('id')!='archive']
            assert len(q)==(20 if name=='remix' else 80)
            w.writerow([name,k,len(q),*[round(float(np.mean([float(r[j]) for r in q])),4) if j in q[0] else '' for j in ['dt','far','near']],*[sum(int(r[j]) for r in q) if q[0].get(j) else '' for j in ['resets','over']]])
