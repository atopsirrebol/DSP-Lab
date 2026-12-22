import numpy as np, wave, sys, subprocess, pathlib
def read(path):
    with wave.open(str(path),'rb') as f:
        assert (f.getnchannels(),f.getframerate(),f.getsampwidth())==(1,16000,2)
        return np.frombuffer(f.readframes(f.getnframes()),'<i2')/32768.
def write(p,y):
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.clip(np.rint(y*32768),-32768,32767).astype('<i2').tobytes())
def run(far,mic,out,exe):
    x,d=read(far),read(mic)
    assert len(x)==len(d)>0
    out=pathlib.Path(out)
    out.mkdir(exist_ok=True,parents=True)
    z=np.pad(np.column_stack([x,d]),((0,2560-len(x)%2560),(0,0)))
    z.tofile(out/'pair.bin')
    subprocess.run([exe,str(out/'pair.bin'),str(out/'aec3.bin')],check=True)
    a=np.fromfile(out/'aec3.bin')
    assert len(a)==len(z) and np.isfinite(a).all()
    print(len(x),max(abs(a)),np.std(a))
    (out/'length.txt').write_text(str(len(x)))
if __name__=='__main__':run(*sys.argv[1:])

