from common import *
import time
nets={'buffered':Fast(buffered=True),'v9':Live(),'full':Fast(),'no_gain':Fast(attenuate=False),'open':Fast(guard=False)}
if '--archive' in sys.argv:
    a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
    with open('real.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('method far late near_change peak over events'.split())
        for k in [*nets,'aec3']:
            y=aec(a,'hist') if k=='aec3' else run(nets[k],a)
            j=slice(304000,368000)
            w.writerow([k,erle(a[1,48000:256000],y[48000:256000]),erle(a[1,160000:256000],y[160000:256000]),db(y[j]-a[1,j]),abs(y).max(),sum(abs(y)>=1),sum(e[5] for e in nets[k].trace) if k in ('full','buffered','open') else ''])
with open('../NeuralAEC01/manifest.csv') as f:cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
with open('regression.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('group id method dt far near over'.split())
    for r in cases:
        g,i=r['group'],r['seed'];p=root/g/i
        a=np.fromfile(p/'pair.bin').reshape(-1,2)[:96000].T
        s=np.load(p/'truth.npz')['s'];idx=np.arange(96000)
        far=slice(12800,int(r['start']));near=slice(55200,63680)
        dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
        for k in ('v9','full','buffered','no_gain','aec3'):
            y=np.fromfile(cache/g/i/'aec3.f32',dtype='f') if k=='aec3' else run(nets[k],a)
            w.writerow([g,i,k,snr(s[dt],y[dt]),erle(a[1,far],y[far]),snr(s[near],y[near]),sum(abs(y)>=1)])
        f.flush()
