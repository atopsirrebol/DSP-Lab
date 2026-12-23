"""Redraw from published tables, Python 3, no audio required."""
import csv,statistics
from pathlib import Path
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
data=rows('results')
def get(k,case='real',col='far'):
    return float(next(r[col] for r in data if r['id']==k and r['case']==case))
def chart(name,title,note,items,limit):
    h=158+len(items)*48
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 {h}" font-family="Segoe UI,Microsoft YaHei,sans-serif"><rect width="980" height="{h}" rx="18" fill="#0c1a2b"/>']
    def text(x,y,t,size=18,color='#e6edf6'):
        s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{t}</text>')
    text(34,38,'DSP LAB    /    AEC 04                                      16 kHz     •     dB',16,'#70dec8')
    text(34,80,title,28)
    for i,(label,v,c) in enumerate(items):
        y=111+i*48
        text(34,y+17,label)
        for width,col in [(565,'#203651'),(565*v/limit,c)]:
            s.append(f'<rect x="302" y="{y}" width="{width:.2f}" height="20" rx="5" fill="{col}"/>')
        text(884,y+17,f'{v:.2f}')
    text(34,h-24,note,16,'#b7c9dc')
    Path(name+'.svg').write_text(''.join(s)+'</svg>',encoding='utf8')
a,b,c='#64dfc5','#85afff','#ffa866'
chart('tail','同一段录音，拿掉一项之后还剩多少衰减？','3–16 s   ·   麦克风与输出的能量比   ·   没有干净近端参考，无法据此评价音质',[
(label,get(k),col) for k,label,col in [('w0','AEC3   完整版',b),('w12','去掉混响尾部',b),('w13','去掉增益上下限',b),('w15','两项同时关闭',c),('p10','P10   上一篇',c),('q0','Q0   本篇',a),('q2','Q2   去掉尾部',a),('q5','Q5   单帧更新近端参考',a)]],50)
check=rows('check')
def val(k):return statistics.mean(float(r['snr_db']) for r in check if r['method']==k and r['level']=='0.18')
chart('risk','弱近端双讲，换一条回声路径再测','7–11 s   ·   已知目标信号的 SNR   ·   长尾组取三个种子的 dB 均值，越高越好',[
(f'{label}   {k.upper()}',val(k) if i else get(k,'weak','mix_or_dt'),col)
for i,label in enumerate(['原合成路径','随机长尾']) for k,col in [('p10',b),('q0',c),('q6',a)]],25)
