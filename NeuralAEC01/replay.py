"""Same training budget. Replay 32 original AEC07 training scenes, not its tests."""
from pathlib import Path
import sys,numpy as np,importlib.util
from concurrent.futures import ThreadPoolExecutor
spec=importlib.util.spec_from_file_location('prior','../AEC07/scenes.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
root=Path(sys.argv[1])
def make(i):return prior.make(root/'replay'/str(i),i,'train',sys.argv[2])
with ThreadPoolExecutor(4) as pool:old=list(pool.map(make,range(1000,1032)))
with np.load(root/'full.npz') as full,np.load(root/'plain.npz') as plain:
    np.savez(root/'balanced.npz',**{k:np.vstack([full[k][:96*750],plain[k][96*750:128*750],*[v[i] for v in old]]) for i,k in enumerate(['x','y'])})
