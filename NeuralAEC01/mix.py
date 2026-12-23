"""Deterministic Mini LibriSpeech mixer. No private data needed for training."""
import io,hashlib,tarfile,json,csv,sys,subprocess as sp
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import soundfile as sf
FS=16000;B=128;N=6*FS
def bank(root,split):
    arc=root/(split+'.tar.gz')
    md5={'train':'5df7d4e78065366204ca6845bb08f490','dev':'6d7ab67ac6a1d2c993d050e16d61080d'}
    with arc.open('rb') as f:
        if hashlib.file_digest(f,'md5').hexdigest()!=md5[split]:raise ValueError('Check OpenSLR archive')
    speakers={}
    with tarfile.open(arc) as t:
        for f in t:
            if not f.isfile() or not f.name.endswith('.flac'):continue
            stem=Path(f.name).stem;who=stem.split('-')[0]
            path=root/'flac'/(stem+'.flac')
            path.parent.mkdir(exist_ok=True)
            if not path.exists():path.write_bytes(t.extractfile(f).read())
            speakers.setdefault(who,[]).append(path)
    return {k:sorted(v) for k,v in sorted(speakers.items())}
def rms(x):return np.sqrt(np.mean(x*x)+1e-18)
def normalize(x):return x/max(1e-6,rms(x))
def read_voice(files,rng):
    chunks=[];size=0;ids=[]
    while size<N:
        p=files[rng.integers(len(files))]
        a,fs=sf.read(p)
        assert fs==FS and a.ndim==1
        ids.append(p.stem);chunks.append(a);size+=len(a)
    pos=int(rng.integers(size-N+1))
    y=np.concatenate(chunks)[pos:pos+N]
    return normalize(y-y.mean()),'+'.join(ids),pos
def conv(x,h):
    n=1<<(len(x)+len(h)-2).bit_length()
    return np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(h,n),n)[:len(x)]
def rir(rng,rt,scale):
    # Direct path, discrete early reflections and exponentially decaying diffuse field.
    h=np.zeros(max(800,int(rt*FS)));h[0]=rng.choice([-1,1])
    for j in range(8):
        k=int(rng.integers(30,740));h[k]+=rng.uniform(-.28,.28)*np.exp(-k/650)
    tail=rng.normal(size=len(h))*10**(-3*np.arange(len(h))/(FS*rt))
    tail[:320]=0;h+=tail*scale/np.linalg.norm(tail)
    return h
def synth(bank,seed,kind,external=None):
    rng=np.random.default_rng(seed)
    far,near=rng.choice(list(bank),2,replace=False)
    x,fx,ox=read_voice(bank[far],rng);s,fs,os=read_voice(bank[near],rng)
    if external is not None:
        s=normalize(external-external.mean());fs='external';os=0
    stress=kind=='stress'
    raw=kind=='plain'
    ser=[-10,-5,0,5,10][seed%5]
    start=int(rng.uniform(1.45,2.55)*FS);stop=int(rng.uniform(4.5,5.5)*FS)
    # Known on/off regions. Silence internal to natural speech is retained.
    s[:start]=0;s[stop:]=0
    x[3*FS:4*FS]=0
    x*=rng.uniform(.035,.09)
    delay=int(rng.integers(24,289) if not stress else rng.integers(285,390))
    ppm=float(rng.choice([-300,-100,0,100,300] if not stress else [-480,460]))
    rt=rng.uniform(.15,.50) if not stress else rng.uniform(.55,.76)
    drive=float(rng.choice([0.,.3,.7,1.4]) if not stress else 1.8)
    switch=int(rng.uniform(1.2,5.3)*FS) if seed%3==0 else -1
    scale=rng.uniform(.07,.40) if not stress else .52
    h=rir(rng,rt,scale);h2=rir(rng,rt,scale)
    if raw:
        rt=0;drive=0;ppm=0;delay=56;scale=0
        h=np.array([h[0]]);h2=np.r_[np.zeros(47),h2[0]]
    z=np.tanh(drive*normalize(x))/drive if drive else normalize(x)
    idx=np.arange(N)
    lag=delay+ppm*1e-6*idx
    def through(h):return np.interp(idx-lag,idx,conv(z,h),left=0.)
    echo=through(h)
    if switch>=0:echo[switch:]=through(h2)[switch:]
    echo=normalize(echo)*rng.uniform(.018,.055)
    mask=(idx>=start)&(idx<stop)&((idx<3*FS)|(idx>=int(4.10*FS)))
    s*=rms(echo[mask])*10**(ser/20)/max(1e-9,rms(s[mask]))
    noise=rng.normal(0,rng.uniform(.0002,.0018),N)
    d=echo+s+noise
    common=max(1.,np.max(np.abs(np.stack([x,d,s,echo])))/.94)
    x/=common;d/=common;s/=common;echo/=common
    achieved=20*np.log10(rms(s[mask])/rms(echo[mask]))
    assert abs(achieved-ser)<.01,(seed,achieved)
    # Zero pad to preserve final WOLA block. Supervision ignores padding.
    j=idx[B-1::B]
    labels=np.column_stack([np.mean(s.reshape(-1,B)**2,1)>1e-7,(j>=switch)&(j<switch+8192)&(switch>=0)])
    meta=dict(group=kind,seed=seed,far=fx,far_offset=ox,near=fs,near_offset=os,ser=ser,delay=delay,
              ppm=ppm,rt=round(rt,5),drive=drive,tail=round(scale,5),start=start,stop=stop,switch=switch)
    return meta,x,d,s,echo,labels
def write(p,scene,exe):
    meta,x,d,s,e,labels=scene
    p.mkdir(exist_ok=True,parents=True)
    np.pad(np.column_stack((x,d)),((0,B),(0,0))).tofile(p/'pair.bin')
    np.pad(s,(0,B)).tofile(p/'target.bin')
    np.savez(p/'truth.npz',s=s,e=e,labels=labels)
    sp.run([exe,p],check=True)
    v=np.fromfile(p/'examples.bin').reshape(-1,117)[:-1]
    assert len(v)==len(labels) and np.isfinite(v).all()
    return meta,v[:,:101],np.column_stack([v[:,101:],labels])
if __name__=='__main__':
    root=Path(sys.argv[1]);exe=sys.argv[2]
    train=bank(root,'train');dev=bank(root,'dev')
    assert not set(train)&set(dev)
    print('Speakers',len(train),len(dev),flush=True)
    metadata=[]
    for kind,offset,n in [('full',10000,160),('plain',10000,160),('test',20000,50),('stress',30000,30)]:
        def one(i):
            v=synth(train if offset==10000 else dev,i,kind)
            return write(root/kind/str(i),v,exe)
        with ThreadPoolExecutor(4) as pool:batch=list(pool.map(one,range(offset,offset+n)))
        metadata.extend(r[0] for r in batch)
        if offset==10000:
            np.savez(root/(kind+'.npz'),x=np.vstack([v[1] for v in batch]),y=np.vstack([v[2] for v in batch]))
        print(kind,len(batch),flush=True)
    with open('manifest.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=metadata[0]);w.writeheader();w.writerows(metadata)
