from common import *
nets={'buffered':Fast(buffered=True),'v9':Live(),'full':Fast(),'no_gain':Fast(attenuate=False),'locked':Fast(detect=False),'fixed':Fast(dynamic=False),'no_clock':Fast(drift=False)}
with open('switch.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['group','id','method','first250','first_hit_ms','events','dt_blocks','fast_blocks',*np.arange(-.5,1.5,.05).round(2)])
    for g in ('d0_jump1','d1.8_jump1','d0_jump0','d1.8_jump0'):
        for i in range(20000,20012):
            a,ref=original(g,i)
            for k in ['aec3',*nets]:
                if k not in ('aec3','v9','full','buffered') and g.endswith('0'):continue
                y=ref if k=='aec3' else run(nets[k],a)
                diag=event(nets[k]) if isinstance(nets.get(k),Fast) else ['']*4
                w.writerow([g,i,k,erle(a[1,48000:52000],y[48000:52000]),*diag,*[erle(a[1,j:j+800],y[j:j+800]) for j in range(40000,72000,800)]])
                if g.endswith('1') and k in ('aec3','v9','full','buffered'):y.astype('f').tofile(work/f'{g}_{i}_{k}.f32')
            f.flush()
