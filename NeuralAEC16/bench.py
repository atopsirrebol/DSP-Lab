"""Offline signal and timing diagnostics. Never publish audio or device metadata."""
import sys,json,hashlib,subprocess,tempfile
from pathlib import Path
import numpy as np,soundfile as sf
import torch
F=16000
def db(x):return float(10*np.log10(np.mean(np.square(x))+1e-16))
from cap02 import plan
def level(y):return round(db(y),2)
def pilot(y,x,t):
    i=t*F
    w=x[i:i+6400]
    q=y[i-400:i+8000]
    den=np.linalg.norm(w)*np.sqrt(np.convolve(q*q,np.ones(len(w)),'valid'))
    c=np.correlate(q,w)/(den+1e-16)
    k=int(abs(c).argmax())
    return k-400,round(float(abs(c[k])),4)
def webrtc(exe,lab,x,m):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'in';dst=p.with_name('out')
        np.pad(np.stack([x,m],1),((0,640),(0,0))).astype('<f8').tofile(p)
        subprocess.run([exe,str(p),str(dst)]+(['0'] if lab else []),check=True,timeout=35,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        v=np.fromfile(dst,'<f8')[128:128+len(x)]
        if len(v)!=len(x) or not np.isfinite(v).all():raise ValueError('AEC3 invalid')
        return v
def evaluate(folder,cfg):
    p=Path(folder)
    meta=json.loads((p/'meta.json').read_text())
    a,f=sf.read(p/'six.wav');v,h=sf.read(p/'play.wav')
    if not meta['complete'] or f!=F or h!=F or a.shape!=(12*F,6) or v.shape!=(12*F,2):raise ValueError('incomplete session')
    mode,route,gain=[meta[k] for k in ['mode','route','gain']]
    ix=int(route=='R');x=v[:,ix]; m=a[:,2:]
    if cfg.get('source'):
        expected=np.array(plan(cfg['source'],mode,route,gain)).reshape(-1,2)
        if not np.array_equal(expected,32768*v):raise ValueError('wrong reference')
    flags=[]
    if abs(a).max()>=.9999:flags.append('clipped')
    if np.any(np.std(m,0)<1e-7):flags.append('silent')
    if len({z.tobytes() for z in m.T})<4:flags.append('duplicate')
    j=slice(3*F,9*F)
    row=dict(mode=mode,route=route,gain=gain,flags=flags,ref=level(x[j]),mics=[level(z[j]) for z in m.T],xmos=level(a[j,0]),peak=round(float(abs(a).max()),5))
    if mode in ('echo','double'):
        pairs=[[pilot(z,x,t) for t in (1,11)] for z in m.T]
        row['pairs']=pairs
        ok=[i for i,((a1,q),(a2,r)) in enumerate(pairs) if min(q,r)>=.22 and abs(a2-a1)<=8]
        row['trusted']=ok
        if len(ok)<2:flags.append('sync')
        else:
            lags=np.array([pairs[i][0][0] for i in ok])
            if np.ptp(lags)>7:flags.append('geometry')
            drift=float(np.median([pairs[i][1][0]-pairs[i][0][0] for i in ok]))
            row.update(lag=int(np.median(lags)),ppm=round(drift*1e6/(10*F),2))
    if flags:raise ValueError(str(flags))
    lag=row.get('lag',128)
    t=np.arange(len(m))
    idx=t+lag-128+(t-F)*row.get('ppm',0)*1e-6
    d=np.stack([np.interp(idx,t,z,left=0,right=0) for z in m.T],1)
    return row,x,d,a[:,0]

def load_model(src):
    sys.path.insert(0,str(Path(src).resolve()))
    from nkf import NKF
    torch.set_num_threads(1)
    p=Path(src)/'nkf_epoch70.pt'
    if hashlib.sha256(p.read_bytes()).hexdigest()!='850ac29d41870b3256f0ef5d9651a3b9ceef8f475d475bd4cbaf79ff7273c231':
        raise ValueError('official checkpoint required')
    model=NKF()
    model.load_state_dict(torch.load(p,map_location='cpu',weights_only=True))
    return model.eval()

def run(cfg,folders,progress=print):
    model=load_model(cfg['nkf'])
    j=slice(3*F,9*F)
    @torch.no_grad()
    def process(x,d):
        a=np.stack([webrtc(cfg['exe'],cfg.get('lab'),x,z) for z in d.T])
        y=np.stack([model(torch.tensor(x,dtype=torch.float32),torch.tensor(z,dtype=torch.float32)).numpy() for z in d.T])
        if y.shape!=a.shape or not np.isfinite(y).all():raise ValueError('NKF invalid')
        return dict(raw=d.mean(1),nkf=y.astype(float).mean(0),aec3=a.mean(0))
    rows=[];cases={}
    for p in folders:
        r,x,d,z=evaluate(p,cfg)
        key=r['mode']+str(r['gain']) if r['mode']=='echo' else r['mode']
        if key in cases or r['route']!='LR':raise ValueError('unexpected take')
        progress(key)
        y=process(x,d)
        y['xmos']=z
        cases[key]=(x,d,y)
        r['key']=key
        r['levels']={k:level(v[j]) for k,v in y.items()}
        r['series']={k:(10*np.log10(np.mean(v.reshape(-1,1600)**2,1)+1e-16)).round(1).tolist() for k,v in y.items()}
        rows.append(r)
    near=cases['near'][2];s=near['raw'];z=near['xmos']
    c=np.fft.irfft(np.fft.rfft(z,2*len(z))*np.fft.rfft(s,2*len(s)).conj())
    lags=np.arange(-3200,3201);delay=int(lags[np.argmax(abs(c[lags]))])
    aligned=np.roll(z,-delay)
    gains=[]
    for i in range(3*F,9*F,F//2):
        u=s[i:i+F//2]
        if db(u)>-80:gains.append(round(db(aligned[i:i+F//2])-db(u),2))
    if len(gains)<3:raise ValueError('insufficient near voice')
    gain=round(float(np.median(gains)),2)
    for r in rows:r['normalized']=round(r['levels']['xmos']-gain,2)
    # Controlled replay on the real recordings. Keep both sources independent.
    x,d,_=cases['echo6'];n=cases['near'][1]
    mix=[]
    for ser in [-6,0,6,18]:
        voice=n*10**((db(d[j])-db(n[j])+ser)/20)
        target=voice.mean(1)[j];echo=d.mean(1)[j]
        basis=np.stack([target,echo],1)
        score={}
        for k,v in process(x,d+voice).items():
            u=v[j]
            coeff=np.linalg.lstsq(basis,u,rcond=None)[0]
            score[k]=[round(float(20*np.log10(abs(a)+1e-10)),2) for a in coeff]+[round(db(target)-db(u-target),2)]
        mix.append(dict(ser=ser,score=score))
    order=['ambient','echo0','echo3','echo6','near','double']
    return dict(gain=gain,delay=delay,gains=gains,correlation=round(float(np.corrcoef(s[j],aligned[j])[0,1]),3),
                rows=sorted(rows,key=lambda r:order.index(r['key'])),mix=mix)
if __name__=='__main__':
    cfg=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    result=run(cfg,[p.parent for p in Path(cfg['root']).glob('*/meta.json')])
    Path(sys.argv[2]).write_text(json.dumps(result,allow_nan=False))
    print(result['gain'],result['delay'],result['correlation'],result['gains'])
    for r in result['rows']:print(r['key'],r['levels'],r['normalized'])
    print(result['mix'])
