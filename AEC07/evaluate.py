from pathlib import Path
import sys,csv,numpy as np,subprocess as sp,shutil,json
from scenes import scene,B,FS,N
root=Path(sys.argv[1]);exe=sys.argv[2];q6=sys.argv[3]
def run(p):
    if exe!='-':sp.run([exe,p,'weights.txt'],check=True)
    if q6!='-':sp.run([q6,p],check=True)
    sp.run([sys.argv[4],p],check=True)
    return np.loadtxt(p/'state.csv',delimiter=',',skiprows=1)
def score(pred,truth):
    tp=np.sum(pred&truth);fp=np.sum(pred&~truth);fn=np.sum(~pred&truth)
    return [round(float(k),4) for k in [tp/max(1,tp+fp),tp/max(1,tp+fn),2*tp/max(1,2*tp+fp+fn)]]
def db(x):return 10*np.log10(np.mean(x*x)+1e-20)
def outputs(p,n):
    for k in ('mdf3','q6','net','hybrid','switch'):
        off=0 if k=='mdf3' else B
        v=np.fromfile(p/(k+'.bin'))[off:off+n]
        assert len(v)==n and np.isfinite(v).all()
        yield k,v
with open('metrics.csv','w',newline='') as f,open('detect.csv','w',newline='') as g:
    w=csv.writer(f);w.writerow('group seed kind method far_db near_snr near_level_db over'.split())
    u=csv.writer(g);u.writerow('group task rule precision recall f1'.split())
    for split,begin in [('test',3000),('dense',4000)]:
        traces=[];labels=[]
        for i in range(begin,begin+32):
            p=root/str(i);x,d,s,label=scene(i,split)
            r=run(p)
            if i==3000 and (root/'expected.npy').exists():
                ref=np.load(root/'expected.npy')
                diff=abs(np.column_stack((r[:,3:5],r[:,8]))-np.column_stack((ref[:,16:],(ref[:,:15].sum(axis=1)*16-ref[:,0]+ref[:,15]*17)/256)))
                print('max diff',diff.max(),flush=True);assert diff.max()<1e-4
            traces.append(r[125:]);labels.append(label[125:])
            near=s!=0;far=(~near)&(np.arange(N)>=FS)&(np.arange(N)<N-B)
            near[-B:]=False
            for k,y in outputs(p,N-B):
                yy=np.pad(y,(0,B))
                w.writerow([split,i,['stable','path','talk','both'][i%4],k,round(db(d[far])-db(yy[far]),3),
                    round(db(s[near])-db(yy[near]-s[near]),3) if near.any() else '',
                    round(db(yy[near])-db(s[near]),3) if near.any() else '',int(sum(abs(y)>=1))])
        r=np.vstack(traces);t=np.vstack(labels)
        for col,task in enumerate(['near','change']):
            for rule,pred in [('energy',r[:,1]>.1),('msc',(r[:,1]>.1)&((r[:,2]<.25) if not col else (r[:,2]>=.25))),('mlp',r[:,3+col]>.6),('hold',r[:,5+col]>.5)]:
                u.writerow([split,task,rule,*score(pred,t[:,col])])
        f.flush();g.flush()
if len(sys.argv)>5:
    with open('recording.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('case method attenuation_db diff_dbfs snr_db over'.split())
        for path in sys.argv[5:]:
            src=Path(path);p=root/src.name;p.mkdir(exist_ok=True)
            shutil.copyfile(src/'pair.bin',p/'pair.bin')
            run(p)
            if (src/'mdf3.bin').exists():assert (src/'mdf3.bin').read_bytes()==(p/'mdf3.bin').read_bytes()
            d=np.fromfile(p/'pair.bin')[1::2]
            real=src.name=='compare';n=770990 if real else 240000
            if not real:
                import wave
                with wave.open(str(src/'clean.wav')) as a:s=np.frombuffer(a.readframes(n),'<i2')/32768.
            for k,y in outputs(p,n):
                j=slice(3*FS,16*FS) if real else slice(2*FS,5*FS)
                b=slice(7*FS,11*FS);h=slice(19*FS,23*FS)
                w.writerow([src.name,k,round(db(d[j])-db(y[j]),3),round(db(y[h]-d[h]),3) if real else '',
                            '' if real else round(db(s[b])-db(y[b]-s[b]),3),int(sum(abs(y)>=1))])
