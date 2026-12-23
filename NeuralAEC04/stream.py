"""Postfilter only. Each push takes 128 new reference, mic and MDF residual samples."""
import numpy as np
import onnxruntime as ort
class Stream:
    def __init__(self,path):
        opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
        self.net=ort.InferenceSession(str(path),opts,providers=['CPUExecutionProvider'])
        self.win=np.sin(np.pi*(np.arange(256)+.5)/256).astype('f')
        self.reset()
    def reset(self):
        self.h=np.zeros((1,1,40),'f')
        self.old=np.zeros((3,128),'f')
        self.tail=np.zeros(128,'f')
    def push(self,block):
        assert block.shape==(3,128)
        z=np.fft.rfft(np.concatenate([self.old,block],axis=1)*self.win)
        self.old=block.copy()
        u=z/np.sqrt(abs(z)+1e-5)
        x=np.concatenate([u.real,u.imag])[None,None].astype('f')
        a,b,self.h=self.net.run(None,{'frame':x,'state':self.h})
        v=np.fft.irfft(z[2]*(a[0,0]+1j*b[0,0]))*self.win
        y=self.tail+v[:128];self.tail=v[128:]
        return y
if __name__=='__main__':
    from model import *
    import csv,time,sys,onnx
    from pathlib import Path
    root=Path(sys.argv[1])
    with open('timing.csv','w',newline='') as f:
        log=csv.writer(f);log.writerow('model max_wave_error median_us p95_us rtf'.split())
        for k in ['real','complex','tied']:
            net=Mask(k);net.load_state_dict(T.load(k+'.pt',weights_only=True));net.eval()
            path=k+'.onnx'
            T.onnx.export(net,(T.zeros(1,1,6,129),T.zeros(1,1,40)),path,opset_version=17,dynamo=False,
                          input_names=['frame','state'],output_names=['real','imag','next_state'])
            onnx.checker.check_model(path)
            stream=Stream(path);times=[];err=0.
            for g,i in [('test','20000'),('stress','30009')]:
                src=root/g/i
                pair=np.fromfile(src/'pair.bin').reshape(-1,2)[:96000]
                e=np.fromfile(src/'mdf3.bin')[:96000]
                x,z=features(pair,e)
                with T.no_grad():
                    a,b,_=net(x[None],T.zeros(1,1,40))
                    ref=ola(z*T.complex(a[0],b[0])).numpy()
                blocks=np.pad(np.vstack([pair.T,e]).astype('f'),((0,0),(0,128))).reshape(3,-1,128).transpose(1,0,2)
                stream.reset();samples=[]
                for j,block in enumerate(blocks):
                    t=time.perf_counter_ns();samples.append(stream.push(block))
                    if j>=10:times.append((time.perf_counter_ns()-t)/1000)
                y=np.concatenate(samples)[128:]
                err=max(err,float(np.max(abs(y-ref))))
            assert err<1e-4,err
            log.writerow([k,err,np.median(times),np.percentile(times,95),np.mean(times)/8000]);f.flush()