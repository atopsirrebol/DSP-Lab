from cascade import *
import csv
root,models=map(Path,sys.argv[1:3])
st=Cascade(models/'official.onnx','res.onnx')
with open('paths.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['group','id','method',*np.arange(-1,2,.25)])
    with open('../NeuralAEC06/paths.csv') as src:
        for r in list(csv.reader(src))[1:]:
            if r[2] not in ('official','aec3'):continue
            w.writerow(r)
            if r[2]!='official':continue
            p=root/r[0]/r[1]
            a=np.fromfile(p/'pair.bin').reshape(-1,2)[:96000].T
            y=replay(st,a)
            def db(v):return 10*np.log10(np.mean(v.astype(float)**2)+1e-20)
            w.writerow([*r[:2],'cascade',*[round(db(a[1,j:j+4000])-db(y[j:j+4000]),5) for j in range(32000,80000,4000)]])
