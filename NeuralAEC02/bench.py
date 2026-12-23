"""Run inside NeuralAEC02. Outputs stay under session folder."""
from pathlib import Path
import argparse,subprocess,json,base64,io
import numpy as np,soundfile as sf
F=16000
a=argparse.ArgumentParser()
for name in ['folder','model','q6','aec3']:a.add_argument(name,type=Path)
a.add_argument('--archive',action='store_true')
a.add_argument('--listen',action='store_true')
a.add_argument('--label',default='Local recording')
a.add_argument('--lab',action='store_true')
r=a.parse_args()
p=r.folder
meta={} if r.archive else json.loads((p/'sync.json').read_text())
n=770990 if r.archive else F*32
zones=[(3,16),(19,23),(26,44)] if r.archive else [(4,11),(13,17),(19,27)]
pair=np.fromfile(p/'pair.bin').reshape(-1,2)[:n]
assert len(pair)==n and np.isfinite(pair).all()
folder=p/'results';folder.mkdir(exist_ok=True)
src=folder/'pair.bin'
np.pad(pair,((0,640-n%640),(0,0))).tofile(src)
for cmd in [[r.model,folder,'../NeuralAEC01/full.txt'],[r.q6,folder],[r.aec3,src,folder/'aec3.bin']]:
    if cmd[0]==r.aec3 and r.lab:cmd.append(str(0))
    subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
x,d=pair.T
def cut(y,z):return y[z[0]*F:z[1]*F]
def level(y):return 10*np.log10(np.mean(y*y)+1e-15)
def aligned(y):
    lo,hi=np.multiply(zones[1],F)
    if level(d[lo:hi])<-65:raise ValueError('Insufficient near-only level')
    ref=d[lo:hi]
    lag=max(range(-320,321),key=lambda k:np.sum(y[lo+k:hi+k]*ref))
    corr=float(np.sum(y[lo+lag:hi+lag]*ref)/(np.linalg.norm(y[lo+lag:hi+lag])*np.linalg.norm(ref)+1e-14))
    return np.roll(y,-lag)[:n],int(lag),round(corr,3)
signals={'Mic':(d,0,1),'Reference':(x,0,None)}
for key,name in [('MDF + Q6','q6'),('Neural Full','net'),('WebRTC AEC3','aec3')]:
    y=np.fromfile(folder/(name+'.bin'))
    signals[key]=aligned(y) if name=='aec3' else (y[128:128+n],128,None)
if meta.get('board') is not None:signals['XVF3800 DSP']=aligned(np.fromfile(p/'board.bin'))
report=dict(label=r.label,zones=zones,sync=meta,rows=[])
for key,(y,lag,corr) in signals.items():
    assert len(y)==n and np.isfinite(y).all()
    # Do not wrap shifted samples at the edges.
    if key in ('WebRTC AEC3','XVF3800 DSP'):
        if lag<0:y[:-lag]=0
        if lag>0 and key=='XVF3800 DSP':y[-lag:]=0
    def att(z):return level(cut(d,z))-level(cut(y,z))
    values=[att(zones[0]),level(cut(y-d,zones[1])),att(zones[2])]
    line=np.round(10*np.log10(np.mean(y[:n//1600*1600].reshape(-1,1600)**2,axis=1)+1e-15),2)
    row=dict(name=key,values=[round(float(v),3) for v in values],line=line.tolist(),lag=lag,corr=corr,over=int(sum(abs(y)>=1)))
    print(key,row['values'],lag,corr,row['over'])
    if r.listen:
        b=io.BytesIO();sf.write(b,np.clip(y,-1,1),F,format='WAV',subtype='PCM_16')
        row['wav']=base64.b64encode(b.getvalue()).decode()
    report['rows'].append(row)
payload=json.dumps(report,ensure_ascii=False).replace('<',r'\u003c')
(folder/'scores.json').write_text(payload,encoding='utf8')
(folder/'index.html').write_text(Path('view.tpl').read_text(encoding='utf8').replace('DATASET',payload),encoding='utf8')