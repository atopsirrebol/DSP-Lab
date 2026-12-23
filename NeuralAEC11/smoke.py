"""Generate a deterministic four-channel fixture, check the bridge and Python parity."""
from pathlib import Path
import sys,subprocess,tempfile
import numpy as np
import soundfile as sf
sys.path.insert(0,'../NeuralAEC10')
from tracker import Fast
rng=np.random.default_rng(11)
x=rng.normal(0,.05,96000)
d=.6*np.r_[np.zeros(64),x[:-64]]
d[48000:]=.5*x[47760:-240]
d[72000:]+=rng.normal(0,.02,24000)
with tempfile.TemporaryDirectory() as tmp:
    for n in (1,769,95999,96000):
        src=Path(tmp)/'input.wav'
        out=Path(tmp)/f'{n}.wav'
        sf.write(src,np.column_stack([d,d,x,x])[:n],16000,subtype='DOUBLE')
        subprocess.run([sys.executable,'monitor.py','--exe',sys.argv[1],'--input',src,
                        '--ref','2','--mic','0','--offline','--output',out],check=True)
        y,s=sf.read(out)
        assert len(y)==n and s==16000 and np.isfinite(y).all()
    st=Fast(buffered=True)
    st.reset()
    ref=np.concatenate([st.push(b) for b in np.stack([x,d]).reshape(2,-1,256).transpose(1,0,2)]+[st.flush()])
    np.testing.assert_allclose(y,ref[:len(y)],atol=1e-4,rtol=0)
    print('max error',max(abs(y-ref[:len(y)])))
if len(sys.argv)>2:
    sf.write(sys.argv[2],np.column_stack([x,d]),16000,subtype='FLOAT')