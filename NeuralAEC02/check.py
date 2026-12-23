"""Synthetic clock test, no USB or phone required."""
from record import *
from tempfile import TemporaryDirectory
import json
with TemporaryDirectory() as tmp:
    p=Path(tmp)
    prepare(p,None)
    x=read(p/'play.wav')[:,0]
    y=x*.32
    y[12*F:28*F]+=np.random.default_rng(1).normal(0,.02,16*F)
    for ppm in [-150,0,200]:
        b=np.interp((np.arange(N+3*F)-F)/(1+ppm/1e6),np.arange(N),y)
        align(p,np.stack([b]*6,1),2,0)
        assert abs(json.loads((p/'sync.json').read_text())['ppm']-ppm)<5
        assert np.array_equal(np.fromfile(p/'board.bin'),np.fromfile(p/'pair.bin')[1::2])
    try:align(p,np.zeros((N,1)),0,None)
    except ValueError:print('silence rejected')
    else:raise AssertionError()