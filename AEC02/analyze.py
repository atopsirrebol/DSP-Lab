from prepare import *
import csv
def db(v):return 10*np.log10(np.mean(v*v)+1e-16)
def window(t,u):return slice(round(t*16000),round(u*16000))
models=['nlms0','nlms1','nlms2','nlms3','nlms6','nlms7','nlms8','fdaf0','fdaf1','fdaf2','fdaf3','mdf0','mdf1','mdf2','mdf3','mdf4','mdf5','aec3']
def load(dir,sim):
    root=pathlib.Path(dir)
    n=int((root/'length.txt').read_text())
    x,d=np.fromfile(root/'pair.bin').reshape(-1,2)[:n].T
    ys={k:np.fromfile(root/(k+'.bin')) for k in models}
    z=ys['aec3'][:n]
    # Cross-correlation in +/- 20 ms, using a quiet-reference section.
    lo,hi=(84000,108000) if sim else (304000,368000)
    lag=max(range(-320,321),key=lambda i:np.sum(z[lo+i:hi+i]*d[lo:hi]))
    print(dir,'lag',lag)
    assert lag>=0 and len(ys['aec3'])>=n+lag
    ys['aec3']=ys['aec3'][lag:]
    ys={k:y[:n] for k,y in ys.items()}
    assert all(len(y)==n and np.isfinite(y).all() for y in ys.values())
    traces=np.genfromtxt(root/'trace.csv',delimiter=',',names=True,dtype=None,encoding='ascii')
    if sim:s=read(root/'clean.wav')
    with open('synthetic.csv' if sim else 'recording.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['model','abs_peak','over','first_s','norm_max','bypass_pct']+
            (['far_atten','near_snr','double_snr'] if sim else ['atten_3_16','atten_19_23','atten_26_44','atten_46_48','diff_19_23_dbfs']))
        for k,y in ys.items():
            q=traces[(traces['model']==k)&(traces['sample']<n)]
            over=np.where(abs(y)>=1)[0]
            row=[k,round(float(max(abs(y))),4),len(over),round(over[0]/16000,6) if len(over) else '',
                 q['norm'].max() if len(q) else '',round(q['bypass'].mean()*100,3) if len(q) else '']
            def atten(a,b):
                i=window(a,b);return db(d[i])-db(y[i])
            def snr(a,b):
                i=window(a,b);return db(s[i])-db(y[i]-s[i])
            vals=[atten(2,5),snr(5.1,6.9),snr(7,11)] if sim else [atten(a,b) for a,b in [(3,16),(19,23),(26,44),(46,48)]]+[db((d-y)[window(19,23)])]
            w.writerow(row+[round(v,3) for v in vals])
            if not sim and k in ['mdf3','mdf4','aec3','nlms8','fdaf3']:
                write(root/(k+'.wav'),y)
    return x,d,ys,traces
if __name__=='__main__':
    load(sys.argv[2],True)
    x,d,ys,tr=load(sys.argv[1],False)

    # Publish only derived scalar metrics. No WAV or PCM travels with these SVGs.
    def start(title,sub):
        return ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1020 580" font-family="Segoe UI, Arial, sans-serif" fill="#eaf2f8"><rect width="1020" height="580" rx="18" fill="#0c1e2e"/>',
          f'<text x="40" y="48" font-size="26" font-weight="bold">{title}</text><text x="40" y="79" font-size="16" fill="#b0c4d4">{sub}</text>']
    def txt(x,y,v,c='#c1d2df',size=15):
        g.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{v}</text>')
    def line(x,y,r,t,c='#284054'):
        g.append(f'<path d="M{x} {y}L{r} {t}" stroke="{c}"/>')
    def save(name):
        pathlib.Path(name+'.svg').write_text(''.join(g)+'</svg>',encoding='utf8')
    mint,orange,blue='#50e4bf','#ff9b72','#8bbdff'
    g=start('01   /   The spike starts before the loud sound','Original recording   ·   8 ms blocks   ·   vertical line at 25.846625 s (first NLMS overload)')
    X=lambda t:110+850*(t-25.4)/.8
    for j,(title,lo,hi,curves) in enumerate([
        ('Input RMS / dBFS',-100,0,[('far',x,blue),('mic',d,mint)]),
        ('Filter norm / dB',-10,50,[('NLMS 0','nlms0',orange),('NLMS 2','nlms2',mint)]),
        ('Output peak / dBFS',-50,30,[('NLMS 0',ys['nlms0'],orange),('NLMS 8',ys['nlms8'],mint)])]):
        top=132+j*145
        txt(40,top-12,title)
        def Y(v):return top+96*(hi-np.clip(v,lo,hi))/(hi-lo)
        for v in sorted({lo,0,hi}):
            line(110,Y(v),960,Y(v),'#8298a7' if v==0 else '#284054');txt(57,Y(v)+5,str(v))
        line(X(25.846625),top,X(25.846625),top+96,orange)
        for k,(name,z,c) in enumerate(curves):
            txt(725+k*130,top-12,name,c)
            if isinstance(z,str):
                q=tr[tr['model']==z];vals=20*np.log10(q['norm']+1e-10)
            else:
                a=z[:len(z)//128*128].reshape(-1,128)
                vals=10*np.log10(np.mean(a*a,1)+1e-14) if j==0 else 20*np.log10(np.max(abs(a),1)+1e-10)
            points=' '.join(f'{X(i*.008):.1f},{Y(vals[i]):.1f}' for i in range(3175,3276))
            g.append(f'<polyline points="{points}" stroke="{c}" stroke-width="2.4" fill="none"/>')
    for i in range(5):txt(X(25.4+i*.2)-20,550,f'{25.4+i*.2:.1f}s')
    save('onset')
    g=start('02   /   Less output is not always better','Recording   ·   attenuation in dB   ·   negative values mean amplification   ·   same digital input')
    rows={r['model']:r for r in csv.DictReader(open('recording.csv'))}
    txt(236,121,'3–16 s    echo-dominant proxy',mint,18)
    txt(640,121,'26–44 s    mixed interval',blue,18)
    for j,(k,label) in enumerate([('nlms0','NLMS'),('nlms8','NLMS + fallback'),('fdaf3','FDAF dual'),('mdf0','MDF'),('mdf5','MDF old gate'),('mdf3','MDF dual'),('mdf4','MDF dual + RES'),('aec3','WebRTC AEC3')]):
        y=166+49*j
        txt(40,y,label,'#eaf2f8',17)
        for col,field in enumerate(['atten_3_16','atten_26_44']):
            v=float(rows[k][field]);x0=236 if not col else 858
            width=v*(6.2 if not col else 12)
            c=orange if v<0 else blue if col else mint
            g.append(f'<rect x="{min(x0,x0+width)}" y="{y-15}" width="{abs(width)}" height="18" rx="3" fill="{c}"/>')
            txt(x0+width+(8 if v>=0 else -52),y,f'{v:.1f}',c)
    line(858,133,858,525)
    txt(40,554,'No clean near-end track. These bars are level changes, not speech quality scores.')
    save('levels')
