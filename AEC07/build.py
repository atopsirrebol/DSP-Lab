"""Build public visualization using synthetic inference traces only."""
from pathlib import Path
import json,sys,numpy as np,csv
from scenes import scene
root=Path(sys.argv[1])
data=[]
for seed in (3000,3001,3002,3003,4003):
    p=root/str(seed)
    _,_,_,lab=scene(seed,'test' if seed<4000 else 'dense')
    r=np.loadtxt(p/'state.csv',skiprows=1,delimiter=',')
    data.append(np.column_stack([lab,r[:,3:7],r[:,8],np.loadtxt(p/'mix.txt')]).round(4).tolist())
html=Path('view.tpl').read_text(encoding='utf8')
Path('index.html').write_text(html.replace('__DATA__',json.dumps(data,separators=(',',':'))),encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 420" font-family="Microsoft YaHei,Arial,sans-serif"><rect width="1000" height="420" fill="#101d2a" rx="18"/>']
def text(x,y,s,size=16,c='#dfebf4'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{s}</text>')
text(40,43,'DSP LAB   /   AEC 07                                7 058 parameters   ·   8 ms',16,'#78e5cc')
text(40,85,'双讲和路径变化，可以同时发生',30)
r=np.array(data[3])
for j,label,col in [(0,'近端活动','#72e5ca'),(1,'路径变化','#ffad73')]:
    y=211+j*127
    text(38,y-45,label,18,col)
    idx=np.flatnonzero(r[:,j])
    svg.append(f'<rect x="{155+idx[0]*1.06}" y="{y-96}" width="{len(idx)*1.06}" height="96" fill="{col}" opacity=".13"/>')
    pts=' '.join(f'{155+i*1.06:.1f},{y-92*v:.1f}' for i,v in enumerate(r[:,j+2]))
    svg.append(f'<path d="M155 {y}H950" stroke="#52657a"/><polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>')
for i in range(7):text(150+i*132.5,366,str(i)+' s')
text(40,399,'底色是合成标签，曲线是模型分数。启动阶段的误报也保留在图里。  /  seed 3003')
Path('state.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')
