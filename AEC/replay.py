"""python replay.py ./aec far.wav mic.wav private_output"""
import sys, wave, tempfile, subprocess
from pathlib import Path
import numpy as np

def read(path):
    with wave.open(path,'rb') as f:
        if (f.getnchannels(),f.getframerate(),f.getsampwidth())!=(1,16000,2):
            raise ValueError('expected 16 kHz mono signed PCM16')
        return np.frombuffer(f.readframes(f.getnframes()),'<i2')/32768.

def info(name,y):
    assert np.isfinite(y).all()
    print(name,len(y),round(10*np.log10(np.mean(y*y)+1e-20),3),round(np.abs(y).max(),4),int((abs(y)>=1).sum()))

def main(exe,far,mic,out):
    x,d=read(far),read(mic)
    if not len(x) or len(x)!=len(d):
        raise ValueError('use nonempty aligned inputs of equal length')
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    print('track samples rms_dBFS peak clipped_samples')
    info('far',x);info('mic',d)
    with tempfile.TemporaryDirectory() as td:
        n=len(x)
        np.pad(np.column_stack((x,d)),((0,-n%512),(0,0))).tofile(Path(td)/'pair.bin')
        subprocess.run([str(Path(exe).resolve()),'replay',td],check=True)
        for name in ['nlms','fdaf','mdf','mdf_guard','mdf_guard_res']:
            y=np.fromfile(Path(td)/(name+'.bin'),dtype=np.float64)[:n]
            assert len(y)==n
            info(name,y)
            # Leave headroom for audition. Keep output statistics above unscaled.
            y=y/max(1.,abs(y).max()/.8)
            with wave.open(str(out/(name+'.wav')),'wb') as w:
                w.setparams((1,2,16000,0,'NONE',''))
                w.writeframes(np.clip(np.rint(y*32768),-32768,32767).astype('<i2').tobytes())
if __name__=='__main__':
    main(*sys.argv[1:])
