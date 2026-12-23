"""Pack scalar traces. Only the regenerated, verified synthetic inputs may carry audio."""
import numpy as np,base64,wave,io,sys,json,csv
from pathlib import Path
from scenes import cases
root=Path(sys.argv[1]);data={}
def clip(y):
    f=io.BytesIO()
    with wave.open(f,'wb') as out:
        out.setparams((1,2,16000,0,'NONE',''))
        out.writeframes(np.clip(y[96000:176000]*32768,-32768,32767).astype('<i2').tobytes())
    return base64.b64encode(f.getvalue()).decode()
def power(y):return np.mean(y[:256000].reshape(250,1024)**2,axis=1)+1e-18
synth={k:(pair,tau,s) for k,pair,tau,s in cases() if k.endswith('_606')}
for name in ['jump','p300','n300','fixed80','fixed300','p50','p500','gap','jitter','original',*synth]:
    p=root/name
    if not p.exists():continue
    pair=np.fromfile(p/'pair.bin').reshape(-1,2)
    d=pair[:,1]
    a=np.loadtxt(p/'trace.csv',delimiter=',',skiprows=1)
    w=np.loadtxt(p/'w0.csv',delimiter=',')
    idx=np.minimum(16*np.arange(1,251)-1,len(w)-1)
    o={'curves':{},'audio':{},'web':w[idx,1:3].astype(int).tolist()}
    if name in synth:
        ref,tau,s=synth[name]
        assert np.array_equal(pair,ref)
        o['truth']=tau[1023::1024].round(2).tolist()
        o['audio']={'d':clip(d),'s':clip(s)}
    for m in ['a0','a1','a2','a3','a4','a5','a6','a7','w0','w1','w8','w16','w17','w18','w19','a7q6','a0q6']:
        web=m[0]=='w'
        y=np.fromfile(p/(m+'.bin'))[128 if web or m.endswith("q6") else 0:]
        assert len(y)>=256000
        if name in synth and m in ['a1','a7','a7q6','w0']:o['audio'][m]=clip(y)
        v={'db':(10*np.log10(power(d)/power(y))).round(2).tolist()}
        if not web and not m.endswith('q6'):
            r=a[a[:,3]==int(m[1])][:249]
            v['lag']=[None]+[round(l,2) if m=='a0' or ready else None for l,ready in zip(r[:,4],np.cumsum(r[:,7]))]
            v['ppm']=[None]+r[:,5].round(1).tolist()
            if m=='a7':o['raw']=[None]+[round(l,2) if c>=.075 else None for l,c in r[:,1:3]]
        o['curves'][m]=v
    data[name]=o
Path('index.html').write_text(Path('view.tpl').read_text(encoding='utf8').replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False)),encoding='utf8')
if 'fixed80' not in data:sys.exit()
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 454" font-family="Segoe UI,Microsoft YaHei,sans-serif"><rect width="1000" height="454" rx="20" fill="#101e2a"/>']
def label(x,y,t,size=16,color='#d6e7ef'):
    s.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{t}</text>')
label(42,42,'DSP LAB     /     AEC 06                                      16 kHz     •     64 ms',16,'#83e2ce')
label(42,88,'给录音加上 80 ms 延迟，为什么它突然跳回零？',29)
o=data['fixed80']['curves']
for i in [0,20,40,60,80]:
    y=341-i*2.52
    s.append(f'<path d="M90 {y}H945" stroke="#314859"/>')
    label(34,y+5,str(i))
for i in range(5):label(80+i*211,374,format(13.8+i*.25,'.2f')+'s')
for m,c in [('a2','#ff9d77'),('a7','#6ee8ce')]:
    pts=' '.join(f'{90+(t-13.8)*855:.1f},{341-v/16*2.52:.1f}' for t,v in zip(np.arange(1,251)*.064,o[m]['lag']) if 13.8<=t<=14.8)
    s.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round"/>')
label(116,178,'A7   稳定跟踪',18,'#6ee8ce');label(622,290,'A2   误锁零延迟',18,'#ff9d77')
label(42,420,'纵轴为估计总延迟（ms），包含原录音的声学路径。曲线连接相邻观测点。',17)
Path('delay.svg').write_text(''.join(s)+'</svg>',encoding='utf8')
