"""Render selected public examples only. No archive audio is read."""
from pathlib import Path
import numpy as np,sys,json,csv,base64,io,wave
sys.path.insert(0,'../NeuralAEC01')
from mix import bank,synth,N,FS
root,work=map(Path,sys.argv[1:3]);dev=bank(root,'dev')
def wav(y):
    b=io.BytesIO()
    with wave.open(b,'wb') as f:
        f.setparams((1,2,FS,0,'NONE','none'))
        f.writeframes((np.clip(y,-1,1)*32767).round().astype('<i2').tobytes())
    return base64.b64encode(b.getvalue()).decode()
def read(file):
    with open(file+'.csv') as f:return list(csv.DictReader(f))
metrics=read('metrics')
def spec(y):
    blocks=np.lib.stride_tricks.sliding_window_view(y,512)[::320]
    db=20*np.log10(abs(np.fft.rfft(blocks*np.hanning(512))[:,:256])/128+1e-9)
    return base64.b64encode(np.clip((db+95)*3,0,255).astype('u1').tobytes()).decode()
cases=[]
for g in ['test','stress']:
    scores={(r['seed'],r['model']):float(r['dt_snr']) for r in metrics if r['group']==g}
    rank=sorted((scores[i,'complex']-scores[i,'complex_mag'],i) for i,k in scores if k=='complex')
    for delta,i in [rank[-1],rank[0],rank[len(rank)//2]]:
        meta,x,d,s,e,labels=synth(dev,int(i),g)
        p=work/g/i
        assert np.array_equal(np.column_stack([x,d]),np.fromfile(p/'pair.bin').reshape(-1,2)[:N])
        tracks=[]
        for k,y in [('输入',d),('近端',s)]+[(k,np.fromfile(p/(k+'.f32'),dtype='f')) for k in ['aec3','full','real','complex','complex_mag','tied']]:
            tracks.append(dict(name=k,snr=scores.get((i,k)),wav=wav(y),spec=spec(y)))
        phase=np.angle(np.load(p/'complex.npy')[:750,1:128])
        encoded=base64.b64encode(np.clip(128+phase*80,0,255).astype('u1').tobytes()).decode()
        cases.append(dict(meta=meta,tracks=tracks,delta=round(delta,4),phase=encoded))
Path('index.html').write_text(Path('view.tpl').read_text(encoding='utf8').replace('DATASET',json.dumps(cases,separators=(',',':'))),encoding='utf8')
s=read('summary')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 294" fill="#eef5ff" font-family="sans-serif"><rect width="840" height="294" rx="20" fill="#0a1c2d"/><text x="32" y="39" font-size="21">NEURAL AEC   /   04　相位修正帮了多少忙？</text>']
for j,(g,title) in enumerate([('test','常规组 · 50 段'),('stress','压力组 · 30 段')]):
    for k,(m,label,c) in enumerate(zip(['aec3','full','real','complex','complex_mag','tied'],['AEC3','Full','实数','复数','仅模长','复卷积'],['#b3bdcd','#a8b9f7','#55dfc1','#ffb064','#ffe4a9','#d0a2ef'])):
        x=32+j*410;y=105+32*k
        if not k:svg.append(f'<text x="{x}" y="71">{title}　双讲 SNR / dB</text>')
        v=float(next(r['dt_snr'] for r in s if r['group']==g and r['model']==m))
        svg.append(f'<text x="{x}" y="{y}">{label}</text><rect x="{x+100+min(v,0)*25}" y="{y-12}" width="{abs(v)*25}" height="12" fill="{c}"/><text x="{x+334}" y="{y}">{v:.2f}</text>')
Path('cover.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')