"""Synthetic component tests, Python 3.12 + NumPy. No recorded material."""
import numpy as np
import wave, pathlib
out=pathlib.Path('samples')
out.mkdir(exist_ok=True)
r=np.random.default_rng(42)
fs=16000
t=np.arange(fs*4)/fs
def power(x):return np.mean(x*x)
def db(x):return 10*np.log10(x+1e-20)
def score(y,s):return db(power(s)/power(y-s))
def delay(x,d):return np.pad(x,(d,0))[:len(x)]
def save(name,x,y):
    for label,v in [('in',x),('out',y)]:
        assert np.all(np.isfinite(v)) and abs(v).max()<1
        with wave.open(str(out/(name+'_'+label+'.wav')),'wb') as f:
            f.setparams((1,2,fs,0,'NONE',''))
            f.writeframes((v*32767).astype('<i2').tobytes())
def report(k,x,y):print(f'{k},{x:.2f},{y:.2f}')
print('test,before_dB,after_dB')
s=.14*np.sin(2*np.pi*(350*t+130*t*t))*(.6+.4*np.cos(15*t))
noise=lambda:r.normal(0,.04,len(t))
# NLMS with an echo-only adaptation period followed by frozen double talk
far=noise()*2
echo=.7*delay(far,38)+.3*delay(far,102)
near=s*(t>=2)
x=echo+near
w=np.zeros(128);y=x.copy()
for i in range(128,len(t)):
    u=far[i-127:i+1][::-1]
    y[i]-=w@u
    if i<2*fs:w+=.025*y[i]*u/(u@u+1e-7)
report('AEC double-talk SNR',score(x[32000:],near[32000:]),score(y[32000:],near[32000:]))
save('AEC',x,y)
# frame-level gain control
x=s*np.where(t<2,.1,1)
a=x.reshape(-1,320)
y=(a*np.minimum(16,.06/np.sqrt((a*a).mean(1,keepdims=True)+1e-9))).ravel()
gap=lambda v: abs(db(power(v[:32000])/power(v[32000:])))
report('AGC level gap',gap(x),gap(y));save('AGC',x,y)
x=s*4;y=np.sign(x)*np.where(abs(x)>.12,.12*(abs(x)/.12)**.25,abs(x))
report('DRC peak dBFS',db(max(x*x)),db(max(y*y)));save('DRC',x,y)
# Broadside target and independent sensor noise
m=np.array([s+noise() for i in range(4)])
x=m[0];y=m.mean(0)
report('BF SNR',score(x,s),score(y,s));save('BF',x,y)
# Block FFT, independent noise calibration
def fft(v):return np.fft.rfft(v.reshape(-1,640))
def inv(v):return np.fft.irfft(v).ravel()
X=fft(x);P=abs(X)**2
N=(abs(fft(noise()))**2).mean(0)
y=inv(X*np.maximum(.08,1-2*N/(P+1e-12)))
report('NS SNR',score(x,s),score(y,s));save('NS',x,y)
# Coherent target + uncorrelated noise, diffuse coherence assumed zero
Z=fft(m[1])
c=np.real((X*Z.conj()).mean(0))/np.sqrt(P.mean(0)*(abs(Z)**2).mean(0)+1e-12)
c=np.clip(c,0,.999)
cdr=c/(1-c)
y=inv((X+Z)/2*(cdr/(1+cdr)))
report('CDR SNR vs pair mean',score((x+m[1])/2,s),score(y,s));save('CDR',(x+m[1])/2,y)
# Known single reflection
x=s+.55*delay(s,960);y=x-.55*delay(x,960)
report('Dereverb SNR',score(x,s),score(y,s));save('Dereverb',x,y)
wind=np.convolve(noise(),np.ones(100)*.18,'same')
x=s+wind;F=fft(x);F[:,:8]=0;y=inv(F)
report('WNR SNR',score(x,s),score(y,s));save('WNR',x,y)
# One-unit FastICA, instantaneous mixture
M=np.array([[1,.75],[.3,1]])@np.array([s,r.laplace(0,.05,len(t))])
M-=M.mean(1,keepdims=True)
v,U=np.linalg.eigh(np.cov(M));Z=(U.T@M)/np.sqrt(v[:,None])
w=np.array([1.,0.])
for _ in range(50):
    g=np.tanh(w@Z);w=Z@g/len(t)-w*np.mean(1-g*g);w/=np.linalg.norm(w)
u=w@Z
y=max([u,np.array([-w[1],w[0]])@Z],key=lambda v:abs(v@s))
y=y*(y@s)/(y@y)
report('BSS oracle SNR',score(M[0],s),score(y,s));save('BSS',M[0],y)
