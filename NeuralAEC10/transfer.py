from common import *
st=Fast(buffered=True,transfer=True)
with open('transfer.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('case id first250 next500 moves'.split())
    def test(label,i,a,t):
        y=run(st,a)
        w.writerow([label,i,*[erle(a[1,l:r],y[l:r]) for l,r in [(t,t+4000),(t+4000,t+12000)]],len(st.moves)])
        f.flush()
    if '--archive' in sys.argv:
        a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
        for j,step in enumerate([96,192,320,96,192,320]):
            start=16000*(5+2*j)
            b=a[:,start-64000:start+16000].copy()
            b[1,64000:]=a[1,start-step:start+16000-step]
            test('probe',5+2*j,b,64000)
    for g in ['d0_jump1','d1.8_jump1','d0_jump0','d1.8_jump0']:
        for i in range(20000,20012):test(g,i,original(g,i)[0],48000)
