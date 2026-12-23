"""Fit only 0-8 s. All filter coefficients stay in the scratch folder."""
import numpy as np,sys,csv
from pathlib import Path
fs=16000
def db(a):return 10*np.log10(np.mean(a.astype(float)**2)+1e-20)
def basis(x):
    u=x/.1
    return np.array([x,.1*u**2,.1*u**3])
def fit(x,d,L,k):
    # X'X via zero-extended correlations (includes L-1 zero targets at end).
    n=1<<(len(x)+L).bit_length()
    z=np.fft.rfft(basis(x)[:k],n);y=np.fft.rfft(d,n)
    idx=np.arange(L)[None,:]-np.arange(L)[:,None]
    A=np.block([[np.fft.irfft(a*b.conj(),n)[idx] for b in z] for a in z])
    r=np.concatenate([np.fft.irfft(y*a.conj(),n)[:L] for a in z])
    return np.linalg.solve(A+np.diag(.0001*A.diagonal()),r).reshape(k,L)
def apply(x,h):
    return sum(np.convolve(u,v)[:len(x)] for u,v in zip(basis(x),h))
def delay(x,d):
    n=2*len(x)
    c=np.fft.rfft(d,n)*np.fft.rfft(x,n).conj()
    def peak(v):
        i=np.argmax(abs(v[:801]))
        return i
    r=np.fft.irfft(c)
    p=np.fft.irfft(c/(abs(c)+1e-10))
    i=peak(r);j=peak(p)
    a,b,f=np.abs(p[j-1:j+2]) if j else [0,1,0]
    return i,r[i]/(np.linalg.norm(x)*np.linalg.norm(d)+1e-15),j,j+.5*(a-f)/(a-2*b+f+1e-15)
if __name__=='__main__':
    root,work=map(Path,sys.argv[1:3])
    work.mkdir(parents=True,exist_ok=True)
    x,d=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
    with open('fit.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('taps order train validation held'.split())
        for L,k in [(64,1),(256,1),(1024,1),(2048,1),(4096,1),(1024,2),(1024,3)]:
            h=fit(x[:8*fs],d[:8*fs],L,k)
            e=d-apply(x,h)
            scores=[db(d[a*fs:b*fs])-db(e[a*fs:b*fs]) for a,b in [(1,8),(8,10),(10,16)]]
            print(L,k,scores,np.argmax(abs(h[0])),flush=True)
            w.writerow([L,k,*scores])
            if L==4096:np.save(work/'room.npy',h)
            if L==1024:np.save(work/f'h{k}.npy',h)
            if L==4096:

                if k==1:
                    with open('energy.csv','w',newline='') as out:
                        log=csv.writer(out);log.writerow(['start_ms','energy_pct'])
                        for j,v in enumerate(np.split(h[0],256)):log.writerow([j,100*(v@v)/(h[0]@h[0])])
    with open('delay.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('time x_db d_db corr_lag rho phat_lag fractional'.split())
        for i in range(95):
            a,b=np.stack([x,d])[:,i*8000:i*8000+fs]
            w.writerow([.5*i+.5,db(a),db(b),*delay(a,b)])
