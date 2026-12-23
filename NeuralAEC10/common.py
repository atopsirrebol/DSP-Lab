from tracker import *
import csv,subprocess
root,paths,cache,work=map(Path,sys.argv[1:5])
work.mkdir(exist_ok=True,parents=True)
def db(x):return 10*np.log10(np.mean(x.astype(float)**2)+1e-20)
def snr(s,y):return db(s)-db(y-s)
def erle(d,y):return db(d)-db(y)
def aec(a,key):
    p=work/key;p.mkdir(exist_ok=True)
    n=a.shape[1]
    np.pad(a.T,((0,640-n%640),(0,0))).tofile(p/'pair.bin')
    subprocess.run([sys.argv[5],p/'pair.bin',p/'aec.bin']+(['0'] if '--lab' in sys.argv else []),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return np.fromfile(p/'aec.bin')[128:128+n]
def original(g,i):
    p=paths/g/str(i)
    a=np.fromfile(p/'pair.bin').reshape(-1,2)[:96000].T
    return a,np.fromfile(p/'aec.bin')[128:96128]
def run(net,a):
    y=replay(net,a)
    assert y.shape==a[0].shape and np.isfinite(y).all()
    return y
def event(net):
    r=np.array(net.trace)
    # Decision timestamp is the END of the incoming block.
    ms=(r[:,0]+1)*16-3000
    j=(ms>=0)&(ms<=250)
    hits=ms[j&(r[:,5]>0)]
    return [int(hits[0]) if len(hits) else '',int(sum(r[:,5])),int(sum(r[j,6])),int(sum(r[j,8]))]
