from common import *
nets={'buffered':Fast(buffered=True),'full':Fast(),'v9':Live(),'no_gain':Fast(attenuate=False),'open':Fast(guard=False)}
with open('challenge.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('case id ser method early later first_hit_ms events dt_blocks fast_blocks'.split())
    for j in range(12):
        i=j+20000
        x,d=original('d0_jump0',i)[0]
        other=original('d0_jump1',i)[0][1]
        s=np.load(root/'test'/str(i)/'truth.npz')['s']
        # Select an energetic near-end start so the first 250 ms contains speech.
        q=max(range(0,72000,256),key=lambda k:dot(s[k:k+4000]))
        ser=(-5,0,5)[j%3]
        for label in ['dt','both','same_delay','offset']:
            mic=d.copy()
            if label=='both':mic=other.copy()
            if label=='same_delay':mic[48000:80000]=other[48176:80176]
            if label=='offset':
                point=48000+((j*97+39)%256)
                mic[point:]=other[point:]
            target=np.zeros(72000)
            if label in ('dt','both'):
                target[48000:]=s[q:q+24000]*10**((db(mic[48000:52000])-db(s[q:q+4000])+ser)/20)
            a=np.stack([x[:72000],mic[:72000]+target])
            scale=max(1,abs(a).max()/.94,abs(target).max()/.94)
            a/=scale;target/=scale
            start=point if label=='offset' else 48000
            for k in ['aec3',*nets]:
                if k in ('open','no_gain') and label not in ('dt','both'):continue
                y=aec(a,'challenge') if k=='aec3' else run(nets[k],a)
                def score(z):return snr(target[z],y[z]) if label in ('dt','both') else erle(a[1,z],y[z])
                diag=event(nets[k]) if isinstance(nets.get(k),Fast) else ['']*4
                w.writerow([label,i,ser if label in ('dt','both') else '',k,score(slice(start,start+4000)),score(slice(start+4000,72000)),*diag])
            f.flush()
