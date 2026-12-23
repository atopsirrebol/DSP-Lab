from session13 import *
import csv,json,argparse,subprocess,tempfile
p=argparse.ArgumentParser()
p.add_argument('--aec3',required=True)
p.add_argument('--lab',action='store_true')
p.add_argument('--fixtures')
p.add_argument('--engine12')
p.add_argument('--session')
p.add_argument('--order',default='2,3,4,5')
p.add_argument('--board',type=int,default=0)
p.add_argument('--out',required=True,type=Path)
p.add_argument('--variant',choices=['initial','intermediate','final'],default='final')
args=p.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
def webrtc(x,d):
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/'in';dst=Path(tmp)/'out'
        np.pad(np.stack([x,d],1),((0,640-len(x)%640),(0,0))).astype('<f8').tofile(src)
        subprocess.run([args.aec3,src,dst]+(['0'] if args.lab else []),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        y=np.fromfile(dst,'<f8')[128:128+len(x)]
        assert len(y)==len(x) and np.isfinite(y).all()
        return y
def snr(s,y):return db(s)-db(s-y)
def shift(y,k):return np.roll(y,-k)
rows=[]
def run(name,case):
    x,d,board,truth=case
    engine=Engine(args.variant);before=Spatial()
    a3=np.stack([webrtc(x,m) for m in d.T],1)
    ab=Beam();rb=Beam()
    trace=[];out=[]
    for i in range(0,len(x),H):
        j=slice(i,i+H)
        e,b,y,r=engine.push(x[j],d[j])
        pre,pvalid,_=before.scan(d[j])
        r.update(pre=pre,pvalid=bool(pvalid),t=i/F)
        if truth:r['target']=int(truth[1][i])
        trace.append(r)
        out.append([e[:,0],b,y,ab.push(a3[j],r['angle']),rb.push(d[j],r['angle'])])
    m,b,y,z,raw=np.concatenate(out,axis=1)
    far=slice(4*F,11*F);near=slice(13*F,17*F);mix=slice(19*F,27*F)
    def score(method,v,ref,delta=0):
        v=shift(v,delta)
        if not np.isfinite(v).all():raise ValueError('nonfinite')
        rows.append([name,method,round(db(ref[far])-db(v[far]),2),round(db(v[near]-ref[near]),2),
                     round(snr(truth[0][mix],v[mix]),2) if truth else '',round(float(abs(v).max()),5)])
    score('joint_mic0',m,d[:,0]);score('aec3_mic0',a3[:,0],d[:,0])
    ref=shift(raw,4)
    for label,v in [('joint_DAS',b),('joint_DAS_RES',y),('aec3_DAS',z)]:score(label,v,ref,4)
    if board is not None:
        v=board[near];u=d[near,0]
        c=irfft(rfft(v,131072)*rfft(u,131072).conj())
        lags=np.arange(-1600,1601);k=int(lags[abs(c[lags]).argmax()])
        corr=c[k]/(np.linalg.norm(u)*np.linalg.norm(v)+1e-12)
        print('XMOS near delay / correlation',k,corr)
        if abs(k)<1600 and corr>.25 and db(board[far])>-120 and not any(np.array_equal(board,m) for m in d.T):score('XMOS_system',board,d[:,0],k)
        else:print('XMOS skipped: verify channel, level and alignment')
    if truth:
        for key,flag in [('pre','pvalid'),('angle','valid')]:
            a=[r for r in trace if 19<=r['t']<27 and db(truth[0][round(r['t']*F):round(r['t']*F)+H])>-45]
            errors=[abs(r[key]-r['target']) for r in a if r[flag]]
            spatial.append([name,key,len(a),len(errors),round(np.mean(errors),2),round(float(np.percentile(errors,90)),2)])
        (args.out/(name+'.json')).write_text(json.dumps(trace[::5],separators=(',',':')))
    print(name,'ms',np.percentile([r['ms'] for r in trace],[50,99,100]),flush=True)
spatial=[]
if args.session:run('device',load(args.session,tuple(map(int,args.order.split(','))),args.board))
else:
    for drive,name in enumerate(['linear','tanh']):run(name,scene(args.fixtures,drive))
    if args.fixtures and args.engine12 and (Path(args.fixtures)/'archive.in').exists():
        inp=(Path(args.fixtures)/'archive.in').read_bytes()
        x,d=np.frombuffer(inp,'<f8').reshape(-1,2).T
        out=subprocess.check_output([args.engine12,'../NeuralAEC07/res.onnx','one'],input=inp)
        y=np.frombuffer(out,'<f4').reshape(-1,304)[:,48:].ravel()[:len(d)]
        for key,v in [('aec12_one',y),('aec3',webrtc(x,d))]:
            rows.append(['archive',key,round(db(d[48000:256000])-db(v[48000:256000]),2),
                         round(db(v[304000:368000]-d[304000:368000]),2),'',round(float(abs(v).max()),5)])
for path,header,data in [('scores','scene method attenuation_db near_change_dbfs mix_snr_db peak',rows),
                         ('doa','scene stage eligible reported mae_deg p90_deg',spatial)]:
    if data:
        with (args.out/(path+'.csv')).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(header.split());w.writerows(data)