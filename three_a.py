"""Offline 10 ms blocks. Known talk schedule used only to label evaluation."""
import numpy as np
import time
r=np.random.default_rng(42)
fs=16000
t=np.arange(12*fs)/fs
far=.08*r.standard_normal(len(t))*((t<3)|(t>=5))
near=.06*np.sin(2*np.pi*(310*t+31*t*t))*((t>=3)&(t<8))
def shifted(d):
    return np.pad(far,(d,0))[:len(t)]
echo=np.where(t<8,.6*shifted(40)+.19*shifted(95),.5*shifted(63)-.24*shifted(110))
mic=near+echo+.003*r.standard_normal(len(t))
def run(length,mu,gate):
    ref=np.pad(far,(length-1,0))
    w=np.zeros(length)
    residual=np.zeros_like(t)
    result=np.zeros_like(t)
    gains=[]
    gain=1.
    times=[]
    frozen=[]
    for k in range(0,len(t),160):
        start=time.perf_counter()
        ix=slice(k,k+160)
        # Causal gate uses current block power, no oracle activity flag.
        fp=np.mean(far[ix]**2)
        freeze=fp<1e-6 or (gate and np.mean(mic[ix]**2)>.58*fp)
        if gate=="oracle": freeze=fp<1e-6 or 5*fs<=k<8*fs
        frozen.append(freeze)
        for i in range(k,k+160):
            u=ref[i:i+length][::-1]
            e=mic[i]-w@u
            residual[i]=e
            if not freeze:
                w+=mu*e*u/(u@u+1e-7)
        # Stationary known white noise variance, rectangular FFT blocks.
        X=np.fft.rfft(residual[ix])
        z=np.fft.irfft(X*np.maximum(.12,1-160*.003**2/(abs(X)**2+1e-12)))
        level=np.sqrt(np.mean(z*z))
        target=np.clip(.05/(level+1e-6),.25,4) if level>.01 else 1.
        g=gain+(.25 if target<gain else .04)*(target-gain)
        result[ix]=np.clip(z*np.linspace(gain,g,160),-.95,.95)
        gains.append(g)
        gain=g
        times.append(1000*(time.perf_counter()-start))
    def ratio(a,b,l,h):
        j=slice(round(l*fs),round(h*fs))
        return 10*np.log10(np.sum(a[j]**2)/(np.sum(b[j]**2)+1e-15))
    values=[ratio(mic,residual,1,3),ratio(near,residual-near,5,8),
            ratio(mic,residual,8,8.2),ratio(mic,residual,10,12),
            ratio(result,near,3.1,4.9),np.mean(frozen[500:800]),np.percentile(times,95)]
    assert np.isfinite(values).all()
    print(length,mu,gate,*[round(float(v),3) for v in values],sep=',')
print('taps,mu,gate,far_ERLE_dB,double_SNR_dB,early_ERLE_dB,late_ERLE_dB,near_level_change_dB,freeze_fraction,p95_ms')
for config in [(64,.15,True),(128,.15,False),(128,.15,True),(128,.5,True),(128,.15,"oracle")]:
    run(*config)

