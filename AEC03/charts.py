"""Generate the two GitHub figures from scalar metrics only."""
import csv,statistics as st
from pathlib import Path
data={(r['case'],r['mode']):r for r in csv.DictReader(open('metrics.csv'))}
val=list(csv.DictReader(open('validation.csv')))
assert len(data)==138 and len(val)==24
def num(mode,col='far_db',case='real'):return float(data[case,mode][col])
mint='#52e4c5';blue='#86bafa';white='#eff7ff';sub='#b3c7da';orange='#ffb270'
def start():
    return ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 510" font-family="Segoe UI,Arial,sans-serif"><rect width="1000" height="510" rx="16" fill="#0b1d2b"/>']
def text(x,y,t,c=white,n=17):
    g.append(f'<text x="{x}" y="{y}" font-size="{n}" fill="{c}">{t}</text>')
def rect(x,y,w,h,c):
    g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{c}"/>')
def save(name):Path(name+'.svg').write_text(''.join(g)+'</svg>',encoding='utf8')
g=start()
text(42,48,'01    /    WHERE DID 22 dB COME FROM?',mint,23)
text(42,83,'Recording    ·    3–16 s    ·    output attenuation (dB)    ·    all stages use the same microphone input',sub)
for x,c,t in [(243,blue,'Before suppression'),(523,mint,'Net change after suppression')]:
    rect(x,112,16,16,c);text(x+24,126,t)
for i in range(6):
    x=245+13*i*10
    rect(x,152,1,235,'#294254');text(x-6,411,i*10,sub,14)
for i,(label,a,b) in enumerate([('MDF · previous','mdf3','mdf4'),('MDF · P10','mdf3','p10'),('WebRTC AEC3','w1','w0')]):
    v,w=num(a),num(b)
    y=168+81*i
    text(42,y+28,label,white,19)
    rect(245,y,13*v,44,blue);rect(245+13*v,y,13*(w-v),44,mint)
    text(258,y+28,f'{v:.2f}','#0b1d2b',18)
    text(251+13*v,y+28,f'+{w-v:.2f}','#0b1d2b',17)
    text(255+13*w,y+28,f'{w:.2f}',white,20)
text(42,462,'AEC3 minus previous MDF     −4.31 dB before suppression    +    26.33 dB post-stage difference',orange,18)
text(42,489,'The net difference uses unrounded values. Level changes include noise and near-end attenuation.',sub,15)
save('split')
g=start()
text(38,45,'02    /    WHEN THE QUIET VOICE ARRIVES',mint,23)
text(38,80,'Frozen settings    ·    3 new seeds    ·    synthetic double-talk SNR (dB)    ·    higher is better',sub)
for col,level in enumerate(['0.18','0.8']):
    x=40+480*col
    text(x,130,'Weak near end' if not col else 'Regular near end',white,21)
    for i,(mode,label,c) in enumerate([('mdf4','Previous',blue),('p4','Aggressive',orange),('p10','P10',mint),('w0','AEC3',sub)]):
        a=[float(r['snr_db']) for r in val if r['level']==level and r['method']==mode]
        assert len(a)==3
        m=st.mean(a);y=167+i*64
        text(x,y+19,label);rect(x+109,y,m*9.1,23,c)
        text(x+119+m*9.1,y+18,f'{m:.2f}',c,16)
        for v in a:rect(x+109+v*9.1,y+26,2,6,c)
        print(level,mode,m)
text(38,451,'Small marks show each trial. Both sources are colored noise, not human speech.',sub)
text(38,481,'A clean reference makes errors measurable. This is not a conversational quality ranking.',sub,16)
save('weak')
