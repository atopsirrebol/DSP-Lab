"""Embed only aggregate scores and downsampled public scene diagnostics."""
import numpy as np,sys,json,csv
from pathlib import Path
root=Path(sys.argv[1])
def read(p):
    with open(p+'.csv') as f:return list(csv.DictReader(f))
models=['old','plain','full','balanced']
metrics=read('metrics')
summary=read('summary')
cases=[]
for r in read('manifest'):
    g,i=r['group'],r['seed']
    if g not in ('test','stress'):continue
    p=root/g/i
    r['scores']=[]
    r['lines']=[]
    for m in models:
        a=np.loadtxt(p/(m+'.csv'),delimiter=',',skiprows=1)[:750,[3,4,8]]
        r['lines'].append(np.rint(100*a.reshape(150,5,3).mean(1)).astype(int).T.tolist())
        r['scores'].append(float(next(v['dt_snr'] for v in metrics if v['group']==g and v['seed']==i and v['model']==m+'_net')))
    cases.append(r)
page=Path('view.tpl').read_text(encoding='utf8')
Path('index.html').write_text(page.replace('DATASET',json.dumps(cases,separators=(',',':'))),encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 300" font-family="sans-serif" fill="#edfafb"><rect width="860" height="300" rx="18" fill="#0b2030"/><text x="34" y="40" font-size="21">NEURAL AEC   /   01     ·     双讲 SNR 随信回比的变化</text>']
for j,g in enumerate(['test','stress']):
    def X(k):return 60+420*j+81*k
    def Y(v):return 174-7*v
    svg.append(f'<text x="{X(0)}" y="72">{["常规 · 50 段","压力 · 30 段"][j]}</text><path stroke="#638094" d="M{X(0)} 174h324"/>')
    for k in range(5):
        svg.append(f'<text x="{X(k)}" y="262" text-anchor="middle" font-size="13">{k*5-10} dB</text>')
    for m,c in zip(models,['#98acbf','#e5a85d','#52edd0','#b8a1ff']):
        values=[float(r['dt_snr']) for r in summary if r['group']==g and r['ser']!='all' and r['model']==m+'_net']
        points=' '.join(f'{X(k)},{Y(v)}' for k,v in enumerate(values))
        svg.append(f'<polyline points="{points}" fill="none" stroke="{c}" stroke-width="3"/>')
        for k,v in enumerate(values):svg.append(f'<circle cx="{X(k)}" cy="{Y(v)}" r="4" fill="{c}"/>')
        if not j:svg.append(f'<text x="{35+185*models.index(m)}" y="288" fill="{c}">{m}  {np.mean(values):.2f} dB</text>')
Path('cover.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')