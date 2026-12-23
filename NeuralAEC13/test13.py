"""Synthetic geometry, sample-clock and broken channel checks. No devices."""
from session13 import *
import tempfile
x,d,_,truth=scene()
s,t=truth
assert d.shape==(F*32,4)
for start,angle in [(14,-36),(20,12),(24,48)]:
    z=Spatial();beam=Beam()
    for i in range(start*F,start*F+16*H,H):
        u=np.arange(i,i+H)
        m=np.stack([np.interp(u+p*np.sin(np.deg2rad(angle))*F/343,np.arange(len(s)),s) for p in POS],1)
        az,valid,_=z.scan(m)
        y=beam.push(m,az)
    assert valid and abs(az-angle)<=2
    assert np.corrcoef(y,s[u-4])[0,1]>.9
with tempfile.TemporaryDirectory() as name:
    p=Path(name)
    sf.write(p/'play.wav',x,F,subtype='FLOAT')
    a=np.column_stack([d[:,:2],d])
    # Dummy processed slots for alignment testing only, never used in benchmark.
    u=np.arange(34*F)
    six=np.stack([np.interp((u-F)/1.0002,np.arange(len(x)),v,left=0,right=0) for v in a.T],1)
    sf.write(p/'six.wav',six,F,subtype='FLOAT')
    _,m,_,_=load(p)
    assert abs(locate(m[:,0],0)[0]-(F+128))<=1
    assert abs(locate(m[:,0],1)[0]-(30*F+128))<=1
    assert locate(m[:,3],0)[0]-locate(m[:,0],0)[0] in (3,4,5)
    six[:,4]=six[:,3];sf.write(p/'six.wav',six,F,subtype='FLOAT')
    try:load(p)
    except ValueError as e:assert 'duplicated' in str(e)
    else:raise AssertionError('duplicate accepted')
print('geometry, synchronization and duplicate test passed')
