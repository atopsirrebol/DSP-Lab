from cascade import *
import csv
root,models=map(Path,sys.argv[1:3])
st=Stream(models/'official.onnx')
with open('parity.csv','w',newline='') as f:
    log=csv.writer(f);log.writerow(['group','seed','max_wave_error','rms_wave_error'])
    with open('../NeuralAEC01/manifest.csv') as src:
        for r in csv.DictReader(src):
            g,i=r['group'],r['seed']
            if g not in ['test','stress']:continue
            a=np.fromfile(root/g/i/'pair.bin').reshape(-1,2)[:96000].T
            err=replay(st,a)-np.fromfile(models/g/i/'official.f32',dtype='f')
            log.writerow([g,i,abs(err).max(),np.sqrt(np.mean(err**2))])
