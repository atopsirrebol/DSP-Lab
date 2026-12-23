from live import *
from shadow import run
import csv
root,old,work=map(Path,sys.argv[1:4])
work.mkdir(parents=True,exist_ok=True)
def db(x):return 10*np.log10(np.mean(x.astype(float)**2)+1e-20)
nets={'fixed':Live(False),'auto':Live(),'protect':Live(True,True)}
modes={'single':dict(dual=False),'short':dict(parts=4),'flat':dict(tail=False),'constant':dict(variable=False),'open':dict(freeze=False),'dual':{}}
def variants(a):
    n=a.shape[1]
    a=np.pad(a,((0,0),(0,(-n)%N)))
    for name,kw in modes.items():
        y,m=run(a,**kw)
        yield name,y[:n],m.events
    for name,net in nets.items():
        net.reset();out=[]
        for i,b in enumerate(a.reshape(2,-1,N).transpose(1,0,2)):
            out.append(net.spectral(b,y[i*N:i*N+N]))
        yield name,np.concatenate(out+[net.flush()])[:n],None
def score(r,log):
    g,i=r['group'],r['seed'];hist=g=='compare';n=770990 if hist else 96000
    p=root/g/i
    a=np.fromfile(p/'pair.bin').reshape(-1,2)[:n].T;d=a[1]
    if hist:
        far=slice(48000,256000);near=slice(304000,368000)
        ref=np.fromfile(old/g/i/'aec.bin')[128:128+n]
        assert np.array_equal(np.fromfile(old/g/i/'pair.bin').reshape(-1,2)[:n].T,a)
    else:
        s=np.load(p/'truth.npz')['s'];idx=np.arange(n)
        far=slice(12800,int(r['start']));near=slice(55200,63680)
        dt=(idx>=int(r['start']))&(idx<int(r['stop']))&((idx<48000)|(idx>=65600))
        ref=np.fromfile(old/g/i/'aec3.f32',dtype='f')
    import itertools
    for k,y,events in itertools.chain([('aec3',ref,None)],variants(a)):
        assert len(y)==n and np.isfinite(y).all()
        def snr(j):return db(s[j])-db(y[j]-s[j])
        counts=[sum(e[4]==v for e in events) for v in ('promote','rollback')]+[sum(e[2] for e in events)] if events else ['']*3
        log.writerow([g,i,k,'' if hist else snr(dt),db(d[far])-db(y[far]),'' if hist else snr(near),db(y[near]-d[near]),abs(y).max(),sum(abs(y)>=1),*counts,db(d[160000:256000])-db(y[160000:256000]) if hist else ''])
        if hist and k in ('dual','trust'):
            with open('trace.csv' if k=='dual' else 'trust_trace.csv','w',newline='') as f:
                w=csv.writer(f);w.writerow('time coherence held mu event d_db fg_db bg_db out_db'.split())
                for j,c,h,u,event,*powers in events:w.writerow([round(j*.016,3),round(c,4),h,round(u,4),event,*np.round(10*np.log10(np.array(powers)+1e-20),3)])
        if not hist:y.astype('f').tofile(work/(i+'_'+k+'.f32'))
if __name__=='__main__':
    with open('../NeuralAEC01/manifest.csv') as f:cases=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
    if '--archive' in sys.argv:cases.insert(0,dict(group='compare',seed='0'))
    with open('scores.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('group id method dt far near diff peak over promotions rollbacks held late'.split())
        for j,r in enumerate(cases):
            score(r,w);f.flush()
            if j%20==0:print(j,flush=True)
