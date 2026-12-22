import sys,subprocess
from pathlib import Path
import numpy as np
for directory in sys.argv[2:]:
    path=Path(directory)
    for mode in range(10):
        f=path/f'w{mode}.bin'
        subprocess.run([sys.argv[1],str(path/'pair.bin'),str(f),str(mode)],check=True)
        v=np.fromfile(f)
        assert np.isfinite(v).all()
        if mode==0 and (path/"aec3.bin").exists():assert f.read_bytes()==(path/'aec3.bin').read_bytes()

