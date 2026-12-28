"""Aggregate only. The projection remainder includes uncaptured distortion and noise."""
from pathlib import Path
import json,sys,numpy as np
F=16000
J=slice(3*F,9*F)
def db(x):return 10*np.log10(np.mean(x**2)+1e-24)
def amp(a):return 20*np.log10(max(abs(a),1e-10))
def fit(s,e,y):
    M=np.column_stack([s,e])
    a,b=np.linalg.lstsq(M,y,rcond=None)[0]
    u=y-a*s-b*e
    err=np.mean((y-s)**2)
    parts=np.array([(a-1)**2*np.mean(s*s),b*b*np.mean(e*e),np.mean(u*u),2*(a-1)*b*np.mean(s*e)])
    assert np.isclose(err,sum(parts),rtol=1e-6,atol=1e-23)
    return [round(v,3) for v in [amp(a),amp(b),db(s)-db(y-s),*(100*parts/max(err,1e-25)),a,b]]

def match(e,y):
    # Fixed lag, not best of many. Null shifts are descriptive, not independent.
    e=e-e.mean();y=y-y.mean()
    c=np.fft.irfft(np.fft.rfft(y)*np.fft.rfft(e).conj())/(np.linalg.norm(y)*np.linalg.norm(e)+1e-24)
    control=abs(c[4000:-4000:400])
    return [round(v,5) for v in [c[0],np.quantile(control,.95),max(control)]]

def summary(root):
    def read(key):
        with np.load(root/(key+'.npz')) as f:return dict(f)
    ref=read('echo6')['raw'][J]
    real={}
    for key in ['ambient','echo0','echo3','echo6','near','double']:
        case=read(key)
        real[key]={}
        for k,y in case.items():
            if k=='aligned':continue
            z=case['aligned'] if k=='xmos' else y
            trace=10*np.log10(np.mean(y.reshape(120,-1)**2,1)+1e-20)
            real[key][k]=dict(level=round(db(y[J]),2),trace=trace.round(1).tolist(),match=match(ref,z[J]))
    mix={}
    for ser in [-6,0,6,18]:
        case=read('s'+str(ser))
        s=case.pop('voice')[J];e=case.pop('echo')[J]
        mix[ser]={k:fit(s,e,y[J]) for k,y in case.items()}
    return dict(real=real,mix=mix,rho=round(float(np.mean(s*e)/np.sqrt(np.mean(s*s)*np.mean(e*e))),5))
if __name__=='__main__':
    result=summary(Path(sys.argv[1]))
    Path('metrics.json').write_text(json.dumps(result,allow_nan=False))
    print(result['mix'][0],result['rho'])
    for k in ['near','echo6','double']:
        print(k,[(a,b['level'],b['match'][:2]) for a,b in result['real'][k].items()])
