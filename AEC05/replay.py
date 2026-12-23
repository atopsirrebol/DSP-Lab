"""Only use the public synthetic shift712 run. No private audio."""
from pathlib import Path
import numpy as np,csv,base64,io,wave,sys,json
p=Path(sys.argv[1])/'shift712'
x,d=np.fromfile(p/'pair.bin').reshape(-1,2).T
rng=np.random.default_rng(712)
def noise():
    a=rng.normal(0,.05,240000)
    for i in range(1,len(a)):a[i]+=.76*a[i-1]
    return a
ref=noise();s=noise()
assert np.array_equal(ref[:80000],x[:80000])
s[:80000]=0;s[176000:]=0
h=-.78*np.roll(x,55)+.27*np.roll(x,106)+.15*np.roll(x,368);h[:368]=0
h[132800:]=(-.78*np.roll(x,110)+.27*np.roll(x,280)+.15*np.roll(x,400))[132800:]
assert np.allclose(d[:240000],s+rng.normal(0,.001,240000)+h[:240000],rtol=0,atol=1e-12)
lo=112000;hi=176000
def audio(y):
    b=io.BytesIO()
    with wave.open(b,'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.clip(y[lo:hi]*32768,-32768,32767).astype('<i2').tobytes())
    return base64.b64encode(b.getvalue()).decode()
data={'d':audio(d),'s':audio(s)}
for m in ['m0','m2','m3','m4','m6','w']:
    y=np.fromfile(p/(m+'.bin'))[128 if m=='w' else 0:]
    def ratio(j):
        a=slice(j-2048,j)
        return round(float(10*np.log10(np.mean(h[a]**2)/np.mean((s[a]-y[a])**2))),2)
    rows=[]
    if m!='w':
        with open(p/(m+'.csv')) as f:
            for r in list(csv.DictReader(f))[lo//128:hi//128]:
                rows.append([float(r['rate']),int(r['event']),[[int(a),float(b)] for a,b in (v.split(':') for v in r['taps'].split())]])
    data[m]=dict(audio=audio(y),trace=rows,curve=[ratio(j) for j in range(lo+128,hi+1,128)])
Path('index.html').write_text(Path('player.tpl').read_text(encoding='utf8').replace('__DATA__',json.dumps(data,separators=(',',':'))),encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 380" font-family="Segoe UI, Microsoft YaHei, sans-serif"><rect width="960" height="380" rx="18" fill="#0b1826"/>']
def label(x,y,t,c='#dceaf6',sz=16):svg.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{sz}">{t}</text>')
label(40,40,'AEC 05    /    DOUBLE TALK                                      16 kHz   •   128 ms', '#6ee3ca')
label(40,81,'双讲中换一条回声路径，多久能恢复？',sz=28)
for i in [-10,0,10,20,30,40]:
    y=278-i*4
    label(26,y+5,i);svg.append(f'<path d="M65 {y}H918" stroke="#304359"/>')
for i in range(5):label(65+210*i,350,str(7+i)+' s')
for m,c in [('m0','#ffb569'),('m6','#5be1cf')]:
    points=' '.join(f'{65+1.68*(i+1):.1f},{278-v*4:.1f}' for i,v in enumerate(data[m]['curve']))
    svg.append(f'<polyline points="{points}" stroke="{c}" fill="none" stroke-width="2.4"/>')
svg.append('<path d="M338 116V321" stroke="#fff" stroke-dasharray="4 5"/>')
label(350,126,'8.30 s');label(590,105,'M0   原版','#ffb569');label(735,105,'M6   稀疏候选','#5be1cf')
label(40,373,'回声功率 / 输出误差功率（dB）  ·  已知近端目标的合成实验，种子 712',sz=14)
Path('recovery.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')
