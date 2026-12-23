from pathlib import Path
import csv,json
def read(k):
    with open(k+'.csv') as f:return list(csv.DictReader(f))
data={k:read(k) for k in ['blind','real','delay','fit','energy','remix']}
assert len(data['blind'])==21 and len(data['remix'])==104
Path('index.html').write_text(Path('chart.tpl').read_text(encoding='utf8').replace('PAYLOAD',json.dumps(data)),encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 300" font-family="sans-serif" fill="#eefaff"><rect width="850" height="300" rx="18" fill="#102632"/><text x="28" y="40" font-size="20">NEURAL AEC　08　　 真实录音 · 10–16 秒留出段远端衰减</text>']
for j,(k,label) in enumerate([('v7','手记 07'),('new','电平调整 + 恢复'),('aec3','WebRTC AEC3'),('room','校准 FIR'),('room_res','校准 FIR + RES')]):
    if k=='new':r=next(a for a in data['blind'] if a['mode']=='Recovery' and a['scale']=='0.2' and a['res']=='old')
    else:r=next(a for a in data['real'] if a['method']==k)
    v=float(r['held']);x=v*7.4;y=82+44*j;c='#f9b974' if j>=3 else '#70dabc'
    svg.append(f'<text x="28" y="{y}">{label}</text><rect x="190" y="{y-16}" width="{x}" height="20" rx="4" fill="{c}"/><text x="{202+x}" y="{y}">{v:.2f} dB</text>')
Path('cover.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')
