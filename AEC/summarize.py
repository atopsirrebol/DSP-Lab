"""Run after compiling the lab. Standard library only."""
from pathlib import Path
from collections import defaultdict
from statistics import mean,stdev
import csv
root=Path(__file__).parent
groups=defaultdict(list)
with (root/'results.csv').open() as f:
    for row in csv.DictReader(f):
        groups[(row['algorithm'],row['detector'],row['res'])].append(row)
metrics=list(row)[5:]
assert len(groups)==23
with (root/'summary.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['algorithm','detector','res']+[k+'_'+s for k in metrics for s in ['mean','sd']])
    for key,rows in groups.items():
        assert sorted(int(r['seed']) for r in rows)==list(range(41,46))
        values=[[float(r[k]) for r in rows] for k in metrics]
        writer.writerow([*key,*[round(fn(v),4) for v in values for fn in (mean,stdev)]])
        print(*key,*[round(mean(v),3) for v in values])
for alg in ['MDF','weak']:
    for seed in range(5):
        oracle=groups[alg,'2','0'][seed]
        assert float(oracle['recall'])==1 and float(oracle['false_alarm'])==0
for mode in '01234':
    for seed in range(5):
        assert len({groups['MDF',mode,r][seed]['linear_erle_db'] for r in '012'})==1


# Plot paired outcomes without a plotting dependency.
with (root/'holdout.csv').open() as f:
    test=list(csv.DictReader(f))
assert len(test)==115
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 420" font-family="sans-serif" fill="#dcebf4"><rect width="960" height="420" rx="18" fill="#0b1e2d"/>']
def label(x,y,text,c='#dcebf4',size=16):
    svg.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}">{text}</text>')
label(38,44,'AEC  /  01     ONE MISSED BLOCK', '#63e4c3',19)
label(38,76,'Double-talk SNR (dB)    /    5 runs per panel    /    higher is better')
for h,(dataset,title) in enumerate([(sum(groups.values(),[]),'Tuning'),(test,'Holdout')]):
    left=90+h*458
    label(left,118,title,'#fff',20)
    def y(v):return 320-5.8*v
    for v in [-5,0,10,20,30]:
        label(left-34,y(v)+5,v,'#9fbac7',13)
        svg.append(f'<path d="M{left} {y(v)}h345" stroke="#335064"/>')
    for i in range(5):
        def point(mode):
            rows=[r for r in dataset if r['algorithm']=='MDF' and r['res']=='0' and r['detector']==mode]
            assert len(rows)==5
            return float(rows[i]['double_snr_db'])
        a,b=point('1'),point('4')
        c='#fda474' if a<0 else '#63e4c3'
        x=left+45+i*10
        svg.append(f'<path d="M{x} {y(a)} L{x+210} {y(b)}" stroke="{c}" stroke-width="2"/>')
        for px,v in [(x,a),(x+210,b)]:
            svg.append(f'<circle cx="{px}" cy="{y(v)}" r="4" fill="{c}"/>')
        if a<0:label(x+10,y(a)+3,str(i+(101 if h else 41)),c,13)
    label(left+21,383,'Energy gate')
    label(left+220,383,'Onset ramp')
(root/'paired.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')
