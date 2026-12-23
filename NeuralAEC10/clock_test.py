from common import *
nets={'buffered':Fast(buffered=True),'full':Fast(),'no_clock':Fast(drift=False),'v9':Live()}
with open('clock.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('id ppm method late delay_mae rate_median'.split())
    for i in range(20000,20006):
        x,d=original('d0_jump0',i)[0]
        t=np.arange(len(x))
        for ppm in [-400,0,400]:
            # Positive drift increases microphone lag; playback reference is unchanged.
            a=np.stack([x,np.interp(t*(1-ppm*1e-6),t,d,left=0,right=0)])
            for k in ['aec3',*nets]:
                y=aec(a,'drift') if k=='aec3' else run(nets[k],a)
                err=rate=''
                if k in ('full','no_clock','buffered'):
                    z=np.array(nets[k].trace)[125:]
                    err=np.mean(abs(z[:,3]-(64+(z[:,0]+.5)*N*ppm*1e-6)))
                    rate=np.median(z[:,4])
                w.writerow([i,ppm,k,erle(a[1,32000:],y[32000:]),err,rate])
            f.flush()
