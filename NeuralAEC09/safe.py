import bench as b
from live import Live
import csv,sys
b.modes={'trust':dict(lagged=True,trust=True)}
b.nets={'safe_fixed':Live(False),'safe':Live()}
with open('../NeuralAEC01/manifest.csv') as f:cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
if '--archive' in sys.argv:cases.insert(0,dict(group='compare',seed='0'))
with open('safe.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group id method dt far near diff peak over promotions rollbacks held late'.split())
    for r in cases:b.score(r,w);f.flush()
