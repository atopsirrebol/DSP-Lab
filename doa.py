"""Far-field horizontal linear array. Positive angles point right."""
import argparse, wave
import numpy as np

def estimate(x, fs, spacing=.033):
    if x.ndim != 2 or x.shape[1]!=4 or len(x)<512:
        raise ValueError("Need four ordered raw channels and >=512 samples")
    angles=np.arange(-90,91)
    scores=[]
    for k in range(0,len(x)-511,256):
        frame=x[k:k+512].astype(float)
        if np.max(np.abs(frame))<1e-8:
            continue
        f=np.fft.rfftfreq(1024,1/fs)
        X=np.fft.rfft((frame-frame.mean(0))*np.hanning(512)[:,None],1024,axis=0)
        s=np.zeros(len(angles))
        for i in range(3):
            for j in range(i+1,4):
                g=X[:,i]*X[:,j].conj()
                g/=np.abs(g)+1e-10
                g[(f<300)|(f>4000)]=0
                cc=np.fft.irfft(g,16384)
                lag=np.rint(16*fs*(j-i)*spacing*np.sin(np.deg2rad(angles))/343).astype(int)
                s+=cc[lag]
        scores.append(s)
    if not scores or np.ptp(np.mean(scores,axis=0))<1e-10:
        raise ValueError("No directional evidence")
    return int(angles[np.argmax(np.mean(scores,axis=0))])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("wav",nargs="?")
    p.add_argument("--channels",type=int,nargs=4,default=[0,1,2,3])
    a=p.parse_args()
    if a.wav:
        with wave.open(a.wav) as w:
            if w.getsampwidth()!=2 or w.getframerate()!=16000:
                p.error("Use 16 kHz PCM16 WAV")
            x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())
            print(estimate(x[:,a.channels],16000),"deg")
    else:
        y=np.random.default_rng(42).normal(size=4096)
        for d in [-1,0,1]:
            est=estimate(np.stack([np.roll(y,-d*i) for i in range(4)],1),16000)
            print(d,est)
            assert abs(est-40.5*d)<2
