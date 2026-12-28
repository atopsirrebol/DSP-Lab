"""Read-only channel and timing diagnostics, including interrupted ALSA runs."""
from pathlib import Path
import sys
import numpy as np
import soundfile as sf
from session13 import locate, F, db

def inspect(path):
    a, rate = sf.read(path, always_2d=True)
    if rate != F or a.shape[1] != 6 or not len(a):
        raise ValueError('need nonempty 16 kHz six-channel WAV')
    print(f'{len(a)/F:.3f} s, {rate} Hz. Levels in dBFS. Channel indices start at zero.')
    print('ch peak     start    end     ppm   floor    far    near    mix')
    for j,v in enumerate(a.T):
        pos=[]
        for direction in (0,1):
            try:
                pos.append(locate(v,direction)[0])
            except ValueError:
                pos.append(None)
        drift='-'
        if None not in pos:
            drift=f'{1e6*((pos[1]-pos[0])/(29*F)-1):.1f}'
        values=[]
        for l,r in [(-.8,-.2),(4,11),(13,17),(19,27)]:
            if pos[0] is None:
                values.append('-')
                continue
            i,k=[int(pos[0]+(t-1)*F) for t in [l,r]]
            values.append(f'{db(v[i:k]):.1f}' if 0<=i<k<=len(v) else '-')
        print(j,round(abs(v).max(),5),*pos,drift,*values)
    if len(a)!=34*F or 'partial' in Path(path).name:
        print('Incomplete take. Do not score.')

if __name__=='__main__':
    inspect(sys.argv[1])
