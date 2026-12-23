import csv,numpy as np
def read(file):
    with open(file+'.csv') as f:return list(csv.DictReader(f))
rows=read('scores')+[r for r in read('tracked')+read('safe') if r['method']!='aec3']
methods=list(dict.fromkeys(r['method'] for r in rows))
groups={}
with open('summary.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group method dt far near over median_hold'.split())
    for g in ['all','test','stress']:
        groups[g]={}
        for k in methods:
            q=[r for r in rows if r['method']==k and (r['group']==g or g=='all' and r['group']!='compare')]
            assert len(q)==len(set(r['id'] for r in q))==dict(all=80,test=50,stress=30)[g]
            groups[g][k]=[round(float(np.mean([float(r[j]) for r in q])),4) for j in ['dt','far','near']]
            w.writerow([g,k,*groups[g][k],sum(int(r['over']) for r in q),np.median([int(r['held']) for r in q]) if q[0]['held'] else ''])
with open('steps.csv') as f:
    rd=csv.reader(f);next(rd);steps=list(rd)
with open('steps_safe.csv') as f:
    rd=csv.reader(f);next(rd);steps.extend(r for r in rd if r[2]!='aec3')
paths={}
for g in sorted(set(r[0] for r in steps)):
    paths[g]={}
    for k in ['single','dual','lagged','lag_auto','trust','safe','aec3']:
        a=np.array([r[3:] for r in steps if r[0]==g and r[2]==k],float)
        assert a.shape==(12,12)
        paths[g][k]=a.mean(0).round(3).tolist()
        if __name__=='__main__' and g.endswith('1'):print(g,k,a[:,4].mean().round(2),a[:,8:].mean().round(2))
