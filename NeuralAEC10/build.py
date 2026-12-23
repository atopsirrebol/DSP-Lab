from report import *
from common import original,work,Path,sys,paths as source
import base64,wave,io,json
sys.path.insert(0,'../NeuralAEC01')
from mix import bank,synth
from common import root
dev=bank(root,'dev')
def wav(a):
    with io.BytesIO() as b:
        with wave.open(b,'wb') as f:
            f.setparams((1,2,16000,0,'NONE','none'))
            f.writeframes((np.clip(a,-1,1)*32767).round().astype('<i2').tobytes())
        return base64.b64encode(b.getvalue()).decode()
clips=[]
for g in ['d0_jump1','d1.8_jump1']:
    ref={r['id']:float(r['first250']) for r in subset(switch,'group',g,'aec3')}
    rank=sorted((float(r['first250'])-ref[r['id']],r['id']) for r in subset(switch,'group',g,'buffered'))
    for delta,i in (rank[0],rank[len(rank)//2],rank[-1]):
        x,d=original(g,i)[0]
        clean=synth(dev,int(i),'test')[1].copy();clean[48000:64000]=clean[8000:24000]
        assert np.array_equal(x,clean)
        audio={'mic':wav(d)}
        for k in ('v9','full','buffered','aec3'):
            audio[k]=wav(np.fromfile(work/f'{g}_{i}_{k}.f32',dtype='f'))
        clips.append(dict(id=i,audio=audio,delta=round(delta,2)))
challenge=read('challenge')
tests={}
for key in ['dt','both','same_delay','offset']:
    q=subset(challenge,'case',key,'buffered')
    tests[key]=[sum(bool(r['first_hit_ms']) for r in q),*[round(mean(subset(challenge,'case',key,k),'early'),2) for k in ('v9','buffered','aec3')]]
clock=read('clock')
drift={p:[round(mean(subset(clock,'ppm',p,k),'late'),2) for k in ('no_clock','full','buffered','aec3')] for p in ['-400','0','400']}
data=dict(curves=curves,stats=stats,clips=clips,tests=tests,drift=drift)
Path('index.html').write_text(Path('chart.tpl').read_text(encoding='utf8').replace('PAYLOAD',json.dumps(data)),encoding='utf8')
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 276" font-family="sans-serif" fill="#e8f5ff"><rect width="880" height="276" rx="20" fill="#0f2033"/><text x="30" y="38" font-size="19">NEURAL AEC  /  10　　路径突变后的首个 250 ms　·　远端衰减 dB</text>']
for j,(g,label) in enumerate(zip(['d0_jump1','d1.8_jump1'],['线性播放','强非线性播放'])):
    x=30+430*j
    svg.append(f'<text x="{x}" y="83" fill="#a0bdd3">{label}　 /　12 段</text>')
    for l,(k,name,c) in enumerate(zip(['v9','buffered','aec3'],['手记 09','手记 10','AEC3'],['#829fb9','#63e1ca','#ffb577'])):
        v=stats[g][k];y=124+l*51
        svg.append(f'<text x="{x}" y="{y}">{name}</text><rect x="{x+85}" y="{y-16}" width="{v*7.2}" height="20" rx="4" fill="{c}"/><text x="{x+94+v*7.2}" y="{y}">{v:.2f}</text>')
Path('cover.svg').write_text(''.join(svg)+'</svg>',encoding='utf8')
