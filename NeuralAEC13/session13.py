"""Build synthetic scenes or align a recorded L16K6Ch session."""
from array13 import *
import soundfile as sf
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NeuralAEC02'))
from record import locate,marker

def scene(folder=None,drive=0):
    rng=np.random.default_rng(13)
    n=32*F;t=np.arange(n);sec=t/F
    if folder:
        def speech(name):
            s=np.fromfile(Path(folder)/(name+'.in'),'<f8')[::2]
            return np.resize(s,n)
        x=speech('linear');s=speech('drive')
    else:
        def noise():
            return np.convolve(rng.normal(0,.02,n),.75**np.arange(30))[:n]
        x=noise();s=noise()
    x*=((sec>=2)&(sec<12))|((sec>=18)&(sec<29))
    for i in [1,30]:x[i*F:i*F+6400]=.4*marker(i==30)
    s*=((sec>=13)&(sec<29))
    theta=np.select([sec<17,sec<23],[-36,12],default=48)
    src=x if not drive else .06*np.tanh(x/.06)
    m=[]
    for j,pos in enumerate(POS):
        near=np.interp(t+pos*np.sin(np.deg2rad(theta))*F/343,t,s)
        echo=sum(a*np.interp(t-lag+pos*np.sin(np.deg2rad(angle))*F/343,t,src,left=0)
                 for a,lag,angle in [(.75,128,-60),(.21,263,46),(-.12,449,15),(.08,876,-10)])
        m.append(near+echo+rng.normal(0,.0006,n))
    return x,np.array(m).T,None,(s,theta)

def load(folder,order=(2,3,4,5),board=0):
    folder=Path(folder)
    a,fs=sf.read(folder/'six.wav',always_2d=True)
    x,hz=sf.read(folder/'play.wav',always_2d=True)
    if fs!=F or hz!=F or a.shape[1]!=6 or len(x)!=32*F or sorted(order)!=[2,3,4,5] or board not in (0,1):
        raise ValueError('expected 16k Flex session and confirmed mapping')
    if not np.isfinite(a).all() or abs(a).max()>=.9999:raise ValueError('clipping or invalid')
    m=a[:,order]
    starts=np.array([locate(v,0)[0] for v in m.T])
    ends=np.array([locate(v,1)[0] for v in m.T])
    if max(np.ptp(starts),np.ptp(ends))>7:raise ValueError('inconsistent acoustic peak geometry')
    ratio=np.median(ends-starts)/(29*F)
    if abs(ratio-1)>.0015:raise ValueError('pilot drift / missing samples')
    # One common warp preserves inter-mic delays.
    idx=starts[0]+(np.arange(len(x))-F-128)*ratio
    if idx[0]<0 or idx[-1]>=len(m):raise ValueError('need padding')
    print('pilot offsets',starts,ends,'ppm',round(1e6*(ratio-1),2))
    aligned=np.stack([np.interp(idx,np.arange(len(v)),v) for v in a.T],1)
    m=aligned[:,order]
    if any(np.std(m[l*F:r*F],0).min()<1e-5 for l,r in [(4,11),(13,17),(19,27)]):raise ValueError('silent channel')
    if any(np.array_equal(m[:,i],m[:,j]) for i,j in zip(I,J)):raise ValueError('duplicated channels')
    return x[:,0],m,aligned[:,board],None