from recover import *
from identify import db
import csv
root,models=map(Path,sys.argv[1:3])
a=np.fromfile(root/'compare/0/pair.bin').reshape(-1,2)[:770990].T
class Sync(Recovery):
    def filter_frame(self,x,d,e):
        n=len(self.trips)
        y=super().filter_frame(x,d,e)
        if len(self.trips)>n:self.r.fill(0)
        return y
with open('blind.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow('mode scale res validation held legacy diff_dbfs resets peak'.split())
    for cls,scale in [(Cascade,.2),(Cascade,.35),(Recovery,.35),(Sync,.35),(Sync,1.),(Recovery,.2),(Recovery,.5)]:
        for label,path in [('old','../NeuralAEC07/res.onnx'),('mix','mix.onnx'),('control','control.onnx')]:
            st=cls(models/'official.onnx',path,scale=scale)
            y=replay(st,a);j=slice(304000,368000)
            log.writerow([cls.__name__,scale,label,*[db(a[1,l*16000:r*16000])-db(y[l*16000:r*16000]) for l,r in [(8,10),(10,16),(3,16)]],db(y[j]-a[1,j]),len(st.trips),abs(y).max()])
            f.flush()
