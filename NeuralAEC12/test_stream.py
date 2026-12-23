"""Black-box: output becomes available before EOF; no extra/missing PCM."""
import sys,subprocess,concurrent.futures as cf
from pathlib import Path
import numpy as np
for mode in ([],['one']):
    cmd=[str(Path(sys.argv[1]).resolve()),'../NeuralAEC07/res.onnx']+mode
    with cf.ThreadPoolExecutor(1) as pool:
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            read=pool.submit(p.stdout.read,1216)
            p.stdin.write(bytes(4096));p.stdin.flush()
            if mode:
                try:read.result(.3);raise AssertionError('early block')
                except cf.TimeoutError:pass
                p.stdin.write(bytes(4096));p.stdin.flush()
            a=np.frombuffer(read.result(3),'<f4')
            assert len(a)==304 and a[0]==0 and not a[48:].any()
            p.stdin.close()
            assert len(p.stdout.read())==1216*len(mode)
            assert p.wait(3)==0
        finally:
            if p.poll() is None:p.kill();p.wait()
    for n in [0,1,256,257,769,16001]:
        raw=np.random.default_rng(n).normal(0,.01,(n,2)).astype('<f8').tobytes()
        a=np.frombuffer(subprocess.check_output(cmd,input=raw,timeout=6),'<f4').reshape(-1,304)
        assert np.isfinite(a).all() and np.array_equal(a[:,0],np.arange((n+255)//256))
    for bad in (b'x',np.array([np.nan,0],'<f8').tobytes()):
        assert subprocess.run(cmd,input=bad,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=6).returncode!=0
    print(mode or 'zero','ok')