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
for seed in [20008,20014,20010,30009,30019,30017]:
    g='test' if seed<30000 else 'stress'
    meta,x,d,s,echo,labels=synth(dev,seed,g)
    src=root/g/str(seed)
    assert np.array_equal(np.column_stack([x,d]),np.fromfile(src/'pair.bin').reshape(-1,2)[:N])
    tracks=[]
    for m,y in [('Mic',d),('Target',s)]:tracks.append(dict(name=m,audio=wav(y),spec=spec(y)))
    for r in metrics:
        if r['group']!=g or int(r['seed'])!=seed:continue
        p=work/g/str(seed)/r['model']
        assert (src/'pair.bin').read_bytes()==(p/'pair.bin').read_bytes()
        y=np.fromfile(p/'net.bin')[128:128+N]
        z=np.loadtxt(p/'state.csv',delimiter=',',skiprows=1)[:750,[3,4,8]]
        tracks.append(dict(name=r['model'],snr=r['dt_snr'],audio=wav(y),spec=spec(y),lines=np.round(z.T*100).astype(int).tolist()))
    cases.append(dict(meta=meta,tracks=tracks))
html=Path('view.tpl').read_text(encoding='utf8')
Path('index.html').write_text(html.replace('DATASET',json.dumps(cases,separators=(',',':'))),encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 286" font-family="sans-serif" fill="#eef5ff"><rect width="880" height="286" fill="#101d32" rx="18"/><text x="34" y="40" font-size="22">NEURAL AEC   /   03　记忆能帮上什么忙？</text>']
for j,(g,k,title,scale) in enumerate([('test','dt_snr','常规双讲 SNR',27),('stress','dt_snr','压力双讲 SNR',42),('all','far_db','远端衰减 · 全组',6.4)]):
    x=32+j*282
    svg.append(f'<text x="{x}" y="86" fill="#a6bcd9">{title}  / dB</text>')
    for i,(m,c) in enumerate(zip(['mlp','gru','lstm'],['#9db7e2','#55e3c1','#ffb56b'])):
        v=float(next(r[k] for r in read('summary') if r['group']==g and r['model']==m))
        y=121+58*i
        svg.append(f'<text x="{x}" y="{y}">{m.upper()}</text><text x="{x+213}" text-anchor="end" y="{y}">{v:.2f}</text><rect x="{x}" y="{y+8}" width="{v*scale}" height="9" rx="4" fill="{c}"/>')
Path('cover.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')