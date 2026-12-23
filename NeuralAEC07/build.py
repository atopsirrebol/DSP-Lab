from pathlib import Path
import json
from report import *
import sys,base64,wave,io
sys.path.insert(0,'../NeuralAEC01')
from mix import bank,synth,N,FS
root,work=map(Path,sys.argv[1:3])
dev=bank(root,'dev')
def encode(y):
    with io.BytesIO() as b:
        with wave.open(b,'wb') as f:
            f.setparams((1,2,FS,0,'NONE','none'))
            f.writeframes((np.clip(y,-1,1)*32767).round().astype('<i2').tobytes())
        return base64.b64encode(b.getvalue()).decode()
clips=[]
for g in ['test','stress']:
    rank=sorted((float(rows['cascade'][i]['dt'])-float(r['dt']),i) for i,r in rows['aec3'].items() if r['group']==g)
    for delta,i in [rank[0],rank[-1]]:
        meta,x,d,s,e,_=synth(dev,int(i),g)
        assert np.array_equal(np.column_stack([x,d]),np.fromfile(root/g/i/'pair.bin').reshape(-1,2)[:N])
        tracks={'mic':d,'target':s}
        for k in methods:tracks[k]=np.fromfile(work/g/i/(k+'.f32'),dtype='f')
        clips.append(dict(id=i,prob=np.load(work/g/i/'prob.npy')[:,32].round(4).tolist(),ser=meta['ser'],delta=round(delta,2),audio={k:encode(y) for k,y in tracks.items()},
                          scores={k:round(float(rows[k][i]['dt']),2) for k in methods}))
with open('paths.csv') as f:
    rd=csv.reader(f);next(rd);pathrows=list(rd)
assert len(pathrows)==144
paths={}
for g in sorted(set(r[0] for r in pathrows)):
    paths[g]={}
    for k in ['official','cascade','aec3']:
        a=np.array([r[3:] for r in pathrows if r[0]==g and r[2]==k],float)
        assert a.shape==(12,12)
        paths[g][k]=a.mean(0).round(3).tolist()
        print(g,k,round(a[:,4].mean(),2),round(a[:,8:].mean(),2))
payload=json.dumps(dict(groups=groups,clips=clips,paths=paths))
Path('index.html').write_text(Path('chart.tpl').read_text(encoding='utf8').replace('PAYLOAD',payload),encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 280" font-family="sans-serif" fill="#effaff"><rect width="840" height="280" rx="18" fill="#102334"/><text x="30" y="36" font-size="18">NEURAL AEC　07　　 80 段回放　 /　 双讲 SNR 与远端衰减　 ·　 dB</text>']
for j,(k,title) in enumerate(zip(['nkf','res','cascade','aec3'],['NKF','NKF + RES','完整级联','WebRTC AEC3'])):
    y=80+50*j
    svg.append(f'<text x="30" y="{y+6}">{title}</text>')
    for l,color in enumerate(['#58e4c2','#ffbf74']):
        v=groups['all'][k][l];x=180+l*315;width=v*(17 if not l else 7)
        svg.append(f'<rect x="{x}" y="{y-10}" width="{width}" height="20" rx="4" fill="{color}"/><text x="{x+width+9}" y="{y+6}">{v:.2f}</text>')
svg.append('</svg>')
Path('cover.svg').write_text(''.join(svg),encoding='utf8')
