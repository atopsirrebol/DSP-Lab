"""Regression checks for one complete run. No recordings in the repository."""
import csv,sys,io,wave,base64,json
import numpy as np
from pathlib import Path
root=Path(sys.argv[1])
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
metrics=rows('metrics');cascade=rows('cascade');check=rows('holdout')
names={r['scene'] for r in metrics}
assert len(metrics)==len(names)*15 and len(cascade)==len(names)*2 and len(check)==18
assert all(float(r['over'])==0 for r in metrics+cascade+check)
for name in names:
    p=root/name
    t=np.loadtxt(p/'trace.csv',skiprows=1,delimiter=',')
    assert np.isfinite(t).all() and np.max(abs(t[:,5]))<=700.01
    assert np.all((t[:,6]>=0)&(t[:,6]<=5120))
    if name.startswith('jump_'):
        r=next(r for r in metrics if r['scene']==name and r['model']=='a7')
        assert float(r['jump_ms'])<=256
for r in check:
    if r['model']=='a7':assert abs(float(r['median_ppm'])-float(r['injected']))<5
if len(sys.argv)>2:
    orig=Path(sys.argv[2])
    for a,b in [('w0','aec3'),('a0','mdf3'),('a7q6','q6')]:
        assert (root/'original'/(a+'.bin')).read_bytes()==(orig/(b+'.bin')).read_bytes()
html=Path('index.html').read_text(encoding='utf8')
data=json.JSONDecoder().raw_decode(html.split('const db=',1)[1])[0]
for k,o in data.items():
    assert len(o['curves'])==17 and len(o['web'])==250
    assert all(len(m['db'])==250 for m in o['curves'].values())
    if not k.endswith('_606'):assert not o['audio']
    else:
        assert len(o['audio'])==6
        for b in o['audio'].values():
            with wave.open(io.BytesIO(base64.b64decode(b))) as f:
                assert f.getnframes()==80000 and f.getframerate()==16000
print('PASS',len(metrics),len(cascade),len(check),len(data),'scenes in player')
