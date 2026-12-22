from prepare import *
def fixture(root,exe):
    root=pathlib.Path(root)
    root.mkdir(exist_ok=True,parents=True)
    rng=np.random.default_rng(612)
    n=16000*15
    def source():
        a=rng.normal(0,.05,n)
        for i in range(1,n):a[i]+=.76*a[i-1]
        return a
    x=source();s=source()
    x[5*16000:7*16000]*=.003
    s[:5*16000]=0;s[11*16000:]=0
    d=s+rng.normal(0,.001,n)
    for k,g in [(55,-.78),(106,.27),(368,.15)]:d[k:]+=g*x[:-k]
    for k,v in [('far',x),('mic',d),('clean',s)]:write(root/(k+'.wav'),v)
    run(root/'far.wav',root/'mic.wav',root,exe)
if __name__=='__main__':fixture(*sys.argv[1:])
