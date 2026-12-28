"""Small, deterministic system identification exercise. No microphone required."""
import numpy as np

def experiment():
    rng=np.random.default_rng(17)
    x=rng.normal(size=3000)
    h=np.array([0.,0.,.63,-.24,.08,0.,0.,0.])
    X=np.lib.stride_tricks.sliding_window_view(np.pad(x,(7,0)),8)[:,::-1]
    clean=np.convolve(x,h)[:len(x)]
    assert np.allclose(clean,X@h)
    d=clean+.01*rng.normal(size=len(x))
    lag=np.argmax(np.correlate(d,x,'full'))-len(x)+1
    assert lag==2
    R=X.T@X/len(x);p=X.T@d/len(x)
    ls=np.linalg.lstsq(X,d,rcond=None)[0]
    assert np.allclose(ls,np.linalg.solve(R,p))
    w=np.zeros(8)
    for _ in range(40):w+=.5*(p-R@w)
    assert np.allclose(w,ls,atol=1e-7)
    for method in ['LMS','NLMS','RLS','Kalman']:
        w=np.zeros(8);P=np.eye(8)*10
        for i,(u,y) in enumerate(zip(X,d)):
            e=y-u@w
            if method=='LMS':k=.035*u
            elif method=='NLMS':k=.45*u/(1e-4+u@u)
            elif method=='RLS':
                k=P@u/(.995+u@P@u)
                P=(P-np.outer(k,u@P))/.995
            else:
                P+=np.eye(8)*1e-8
                k=P@u/(1e-4+u@P@u)
                P-=np.outer(k,u@P)
            w+=k*e
            if i in (31,2999):
                print(method,i+1,round(float(20*np.log10(np.linalg.norm(h-w)/np.linalg.norm(h))),2))
        assert np.linalg.norm(h-w)<.03
if __name__=='__main__':experiment()
