"""All audio, including model outputs, stays inside the scratch directory."""
from mix import *
import shutil
root=Path(sys.argv[1]);exe,q6,switch=sys.argv[2:5]
weights={'old':'../AEC07/weights.txt','plain':'plain.txt','full':'full.txt','balanced':'balanced.txt'}
def run(args):sp.run(args,check=True)
def db(y):return 10*np.log10(np.mean(y*y)+1e-20)
def process(row):
    group,seed=row['group'],row['seed']
    p=root/group/str(seed)
    private=group in ('compare','speech','shift','weak','late')
    raw=np.fromfile(p/'pair.bin').reshape(-1,2)
    n=770990 if group=='compare' else (240000 if private else N)
    d=raw[:n,1]
    ser=row.get('ser','')
    idx=np.arange(n)
    if private:
        if group!='compare':
            s,fs=sf.read(p/'clean.wav');assert fs==FS
            dt=(idx>=7*FS)&(idx<11*FS)
            far=(idx>=2*FS)&(idx<5*FS)
            near=(idx>=int(5.1*FS))&(idx<int(6.9*FS)) if group!='late' else None
        else:
            far=(idx>=3*FS)&(idx<16*FS);dt=None
            near=(idx>=19*FS)&(idx<23*FS)
    else:
        s=np.load(p/'truth.npz')['s']
        dt=(idx>=int(row['start']))&(idx<int(row['stop']))&((idx<3*FS)|(idx>=int(4.10*FS)))
        near=(idx>=int(3.45*FS))&(idx<int(3.98*FS))
        far=(idx>=int(.8*FS))&(idx<int(row['start']))
    def read(k):
        j=0 if k=='mdf3' else B
        y=np.fromfile(p/(k+'.bin'))[j:j+n]
        assert len(y)==n and np.isfinite(y).all()
        return y
    def measure(tag,y):
        def snr(j):
            if j is None or group=='compare' or rms(s[j])<1e-5:return ''
            return round(db(s[j])-db(y[j]-s[j]),4)
        delta=round(db(y[near]-d[near]),4) if group=='compare' else ''
        return [group,seed,ser,tag,round(db(d[far])-db(y[far]),4),snr(dt),snr(near),delta,int(sum(abs(y)>=1))]
    rows=[]
    for model,path in weights.items():
        run([exe,p,path])
        if model=='old':
            run([q6,p]);rows.extend(measure(k,read(k)) for k in ('mdf3','q6'))
        run([switch,p])
        r=np.loadtxt(p/'state.csv',delimiter=',',skiprows=1)
        if group=='test' and int(seed)==20000 and (root/(model+'_ref.npy')).exists():
            ref=np.load(root/(model+'_ref.npy'))
            a=np.column_stack((ref[:,16:],(ref[:,:15].sum(1)*16-ref[:,0]+ref[:,15]*17)/256))
            diff=np.max(abs(r[:,[3,4,8]]-a));print(model,'max difference',diff,flush=True)
            assert diff<1e-4
        for k in ['net','hybrid','switch']:
            tag=model+'_'+k
            rows.append(measure(tag,read(k)))
            shutil.copyfile(p/(k+'.bin'),p/(tag+'.bin'))
        shutil.copyfile(p/'state.csv',p/(model+'.csv'))
    return rows
if __name__=='__main__':
    with open('manifest.csv') as f:todo=[r for r in csv.DictReader(f) if r['group'] in ('test','stress')]
    for path in sys.argv[5:]:
        src=Path(path)
        if src.suffix.lower()=='.wav':
            dev=bank(root,'dev')
            with sf.SoundFile(src) as f:
                assert f.channels==4 and f.samplerate==FS and len(f)>=FS*72
                for i in range(10):
                    f.seek((6+6*i)*FS)
                    sample=f.read(N)[:,0]
                    v=synth(dev,50000+i,'archive',sample)
                    todo.append(write(root/'archive'/str(50000+i),v,exe)[0])
        else:
            assert src.name in ['compare','speech','shift','weak','late']
            p=root/src.name/'0';p.mkdir(parents=True,exist_ok=True)
            for k in ['pair.bin','clean.wav']:
                if (src/k).exists():shutil.copyfile(src/k,p/k)
            todo.append(dict(group=src.name,seed=0))
    with open('metrics.csv','w',newline='') as f,ThreadPoolExecutor(4) as pool:
        w=csv.writer(f);w.writerow('group seed ser model far_db dt_snr near_snr mic_diff_dbfs over'.split())
        for i,rows in enumerate(pool.map(process,todo)):
            w.writerows(rows);f.flush()
            if i%20==0:print('tested',i+1,flush=True)
